from __future__ import annotations
from encoding import encode
import bisect
from typing import List, Tuple, Any, Optional


"""B+ tree"""

MAX_CHILDREN = 4
MAX_KEYS = MAX_CHILDREN - 1
MAX_DEPTH = 3

MIN_CHILDREN_INTERNAL = 2
MIN_KEYS_INTERNAL = MIN_CHILDREN_INTERNAL - 1

MIN_KEYS_LEAF = 1


Key = Tuple[Any, str, int]  


class Node:
    def __init__(self, is_leaf: bool):
        self.is_leaf = is_leaf
        self.keys: List[Key] = []


class Leaf(Node):
    def __init__(self):
        super().__init__(True)
        self.values: List[Any] = []
        self.names: List[str] = []  
        self.next: Optional["Leaf"] = None


class Internal(Node):
    def __init__(self):
        super().__init__(False)
        self.children: List[Node] = []


class BPlusTree:
    def __init__(self, L: int = 50):
        self.L = L
        self.root: Node = Leaf()


    def _normalize_name(self, name: str) -> str:
        if not isinstance(name, str):
            raise TypeError("name must be a string")
        name = name.replace("’", "'").replace("ʼ", "'")
        return " ".join(name.strip().split()).casefold()

    def _height(self) -> int:
        h = 1
        cur = self.root
        while not cur.is_leaf:
            cur = cur.children[0]
            h += 1
        return h

    def _ensure_can_grow_root(self):
        if self._height() >= MAX_DEPTH:
            raise ValueError(f"Cannot insert: maximum B+ tree depth is {MAX_DEPTH}")

    def _max_records_capacity(self) -> int:
        return MAX_KEYS * (MAX_CHILDREN ** (MAX_DEPTH - 1))

    def _count_records(self) -> int:
        total = 0
        leaf = self._leftmost_leaf()
        while leaf is not None:
            total += len(leaf.keys)
            leaf = leaf.next
        return total

    def _make_key(self, name: str, record_id: int) -> Key:
        normalized = self._normalize_name(name)
        return (encode(normalized, self.L), normalized, record_id)

    def _name_low_key(self, name: str) -> Key:
        normalized = self._normalize_name(name)
        return (encode(normalized, self.L), normalized, -1)

    def _name_high_key(self, name: str) -> Key:
        normalized = self._normalize_name(name)
        return (encode(normalized, self.L), normalized, float("inf"))

    def _leftmost_leaf(self) -> Leaf:
        cur = self.root
        while not cur.is_leaf:
            cur = cur.children[0]
        return cur

    def _first_key_of_subtree(self, node: Node) -> Key:
        cur = node
        while not cur.is_leaf:
            cur = cur.children[0]
        leaf: Leaf = cur
        return leaf.keys[0]

    def _refresh_internal_keys(self, node: Internal):
        node.keys = [self._first_key_of_subtree(node.children[i]) for i in range(1, len(node.children))]

    def _refresh_keys_upward(self, path: List[Tuple[Internal, int]]):
        for parent, _ in reversed(path):
            self._refresh_internal_keys(parent)

    def _find_leaf(self, key: Key) -> Tuple[Leaf, List[Tuple[Internal, int]]]:
        path: List[Tuple[Internal, int]] = []
        cur = self.root
        while not cur.is_leaf:
            internal: Internal = cur
            i = bisect.bisect_right(internal.keys, key)
            path.append((internal, i))
            cur = internal.children[i]
        return cur, path


    def search(self, name: str) -> List[Any]:
        normalized = self._normalize_name(name)
        low = self._name_low_key(name)
        high = self._name_high_key(name)

        leaf, _ = self._find_leaf(low)
        i = bisect.bisect_left(leaf.keys, low)

        out: List[Any] = []
        cur = leaf
        idx = i

        while cur is not None:
            while idx < len(cur.keys):
                k = cur.keys[idx]
                if k > high:
                    return out
                if k[1] == normalized:
                    out.append(cur.values[idx])
                idx += 1
            cur = cur.next
            idx = 0

        return out

    def range_search(self, name_low: str, name_high: Optional[str]) -> List[Tuple[str, int, Any]]:
        low_norm = self._normalize_name(name_low)
        high_norm = self._normalize_name(name_high) if name_high is not None else None

        low = self._name_low_key(name_low)
        out: List[Tuple[str, int, Any]] = []

        leaf, _ = self._find_leaf(low)
        i = bisect.bisect_left(leaf.keys, low)

        cur = leaf
        idx = i
        while cur is not None:
            while idx < len(cur.keys):
                k = cur.keys[idx]
                current_norm = k[1]

                if high_norm is not None and current_norm > high_norm:
                    return out

                out.append((cur.names[idx], k[2], cur.values[idx]))
                idx += 1
            cur = cur.next
            idx = 0

        return out

    def all_after(self, name: str) -> List[Tuple[str, int, Any]]:
        low = self._name_high_key(name)
        out: List[Tuple[str, int, Any]] = []

        leaf, _ = self._find_leaf(low)
        i = bisect.bisect_right(leaf.keys, low)

        cur = leaf
        idx = i
        while cur is not None:
            while idx < len(cur.keys):
                k = cur.keys[idx]
                out.append((cur.names[idx], k[2], cur.values[idx]))
                idx += 1
            cur = cur.next
            idx = 0

        return out

    def all_before(self, name: str) -> List[Tuple[str, int, Any]]:
        high = self._name_low_key(name)
        out: List[Tuple[str, int, Any]] = []

        cur = self._leftmost_leaf()
        while cur is not None:
            i = bisect.bisect_left(cur.keys, high)
            for j in range(i):
                out.append((cur.names[j], cur.keys[j][2], cur.values[j]))

            if i < len(cur.keys):
                return out

            cur = cur.next

        return out


    def insert(self, name: str, record_id: int, value: Any):
        original_name = " ".join(name.strip().split())
        key = self._make_key(name, record_id)
        leaf, path = self._find_leaf(key)

        i = bisect.bisect_left(leaf.keys, key)

        if i < len(leaf.keys) and leaf.keys[i] == key:
            leaf.values[i] = value
            leaf.names[i] = original_name
            return

        if self._count_records() >= self._max_records_capacity():
            raise ValueError(
                f"Cannot insert: maximum number of records for depth {MAX_DEPTH} "
                f"is {self._max_records_capacity()}"
            )

        leaf.keys.insert(i, key)
        leaf.values.insert(i, value)
        leaf.names.insert(i, original_name)

        if len(leaf.keys) <= MAX_KEYS:
            self._refresh_keys_upward(path)
            return

        self._split_leaf(leaf, path)

    def _split_leaf(self, leaf: Leaf, path: List[Tuple[Internal, int]]):
        split = (len(leaf.keys) + 1) // 2

        right = Leaf()
        right.keys = leaf.keys[split:]
        right.values = leaf.values[split:]
        right.names = leaf.names[split:]

        leaf.keys = leaf.keys[:split]
        leaf.values = leaf.values[:split]
        leaf.names = leaf.names[:split]

        right.next = leaf.next
        leaf.next = right

        if not path:
            self._ensure_can_grow_root()
            new_root = Internal()
            new_root.children = [leaf, right]
            self._refresh_internal_keys(new_root)
            self.root = new_root
            return

        parent, child_idx = path.pop()
        parent.children.insert(child_idx + 1, right)
        self._refresh_internal_keys(parent)

        if len(parent.children) <= MAX_CHILDREN:
            self._refresh_keys_upward(path)
            return

        self._split_internal(parent, path)

    def _split_internal(self, node: Internal, path: List[Tuple[Internal, int]]):
        mid_child = len(node.children) // 2

        right = Internal()
        right.children = node.children[mid_child:]
        node.children = node.children[:mid_child]

        self._refresh_internal_keys(node)
        self._refresh_internal_keys(right)

        if not path:
            self._ensure_can_grow_root()
            new_root = Internal()
            new_root.children = [node, right]
            self._refresh_internal_keys(new_root)
            self.root = new_root
            return

        parent, child_idx = path.pop()
        parent.children.insert(child_idx + 1, right)
        self._refresh_internal_keys(parent)

        if len(parent.children) <= MAX_CHILDREN:
            self._refresh_keys_upward(path)
            return

        self._split_internal(parent, path)


    def delete(self, name: str, record_id: int) -> bool:
        key = self._make_key(name, record_id)
        leaf, path = self._find_leaf(key)

        i = bisect.bisect_left(leaf.keys, key)
        if i >= len(leaf.keys) or leaf.keys[i] != key:
            return False

        leaf.keys.pop(i)
        leaf.values.pop(i)
        leaf.names.pop(i)

        if leaf is self.root:
            if len(leaf.keys) == 0:
                self.root = Leaf()
            return True

        if len(leaf.keys) >= MIN_KEYS_LEAF:
            self._refresh_keys_upward(path)
            return True

        self._rebalance_leaf(leaf, path)
        return True

    def _rebalance_leaf(self, leaf: Leaf, path: List[Tuple[Internal, int]]):
        if not path:
            return

        parent, idx = path.pop()

        left: Optional[Leaf] = parent.children[idx - 1] if idx - 1 >= 0 else None
        right: Optional[Leaf] = parent.children[idx + 1] if idx + 1 < len(parent.children) else None

        if left is not None and left.is_leaf and len(left.keys) > MIN_KEYS_LEAF:
            leaf.keys.insert(0, left.keys.pop())
            leaf.values.insert(0, left.values.pop())
            leaf.names.insert(0, left.names.pop())
            self._refresh_internal_keys(parent)
            self._refresh_keys_upward(path)
            return

        if right is not None and right.is_leaf and len(right.keys) > MIN_KEYS_LEAF:
            leaf.keys.append(right.keys.pop(0))
            leaf.values.append(right.values.pop(0))
            leaf.names.append(right.names.pop(0))
            self._refresh_internal_keys(parent)
            self._refresh_keys_upward(path)
            return

        if left is not None and left.is_leaf:
            left.keys.extend(leaf.keys)
            left.values.extend(leaf.values)
            left.names.extend(leaf.names)
            left.next = leaf.next

            parent.children.pop(idx)
            self._refresh_internal_keys(parent)

            if parent is self.root and len(parent.children) == 1:
                self.root = parent.children[0]
                return

            if len(parent.children) >= MIN_CHILDREN_INTERNAL:
                self._refresh_keys_upward(path)
                return

            self._rebalance_internal(parent, path)
            return

        if right is not None and right.is_leaf:
            leaf.keys.extend(right.keys)
            leaf.values.extend(right.values)
            leaf.names.extend(right.names)
            leaf.next = right.next

            parent.children.pop(idx + 1)
            self._refresh_internal_keys(parent)

            if parent is self.root and len(parent.children) == 1:
                self.root = parent.children[0]
                return

            if len(parent.children) >= MIN_CHILDREN_INTERNAL:
                self._refresh_keys_upward(path)
                return

            self._rebalance_internal(parent, path)
            return

    def _rebalance_internal(self, node: Internal, path: List[Tuple[Internal, int]]):
        if node is self.root:
            if len(node.children) == 1:
                self.root = node.children[0]
            else:
                self._refresh_internal_keys(node)
            return

        if len(node.children) >= MIN_CHILDREN_INTERNAL:
            self._refresh_internal_keys(node)
            self._refresh_keys_upward(path)
            return

        if not path:
            return

        parent, idx = path.pop()

        left: Optional[Internal] = parent.children[idx - 1] if idx - 1 >= 0 else None
        right: Optional[Internal] = parent.children[idx + 1] if idx + 1 < len(parent.children) else None

        if left is not None and (not left.is_leaf) and len(left.children) > MIN_CHILDREN_INTERNAL:
            borrowed_child = left.children.pop()
            node.children.insert(0, borrowed_child)

            self._refresh_internal_keys(left)
            self._refresh_internal_keys(node)
            self._refresh_internal_keys(parent)
            self._refresh_keys_upward(path)
            return

        if right is not None and (not right.is_leaf) and len(right.children) > MIN_CHILDREN_INTERNAL:
            borrowed_child = right.children.pop(0)
            node.children.append(borrowed_child)

            self._refresh_internal_keys(right)
            self._refresh_internal_keys(node)
            self._refresh_internal_keys(parent)
            self._refresh_keys_upward(path)
            return

        if left is not None and (not left.is_leaf):
            left.children.extend(node.children)
            self._refresh_internal_keys(left)

            parent.children.pop(idx)
            self._refresh_internal_keys(parent)

            if parent is self.root and len(parent.children) == 1:
                self.root = parent.children[0]
                return

            if len(parent.children) >= MIN_CHILDREN_INTERNAL:
                self._refresh_keys_upward(path)
                return

            self._rebalance_internal(parent, path)
            return

        if right is not None and (not right.is_leaf):
            node.children.extend(right.children)
            self._refresh_internal_keys(node)

            parent.children.pop(idx + 1)
            self._refresh_internal_keys(parent)

            if parent is self.root and len(parent.children) == 1:
                self.root = parent.children[0]
                return

            if len(parent.children) >= MIN_CHILDREN_INTERNAL:
                self._refresh_keys_upward(path)
                return

            self._rebalance_internal(parent, path)
            return


    def validate(self) -> bool:
        leaf_depths: List[int] = []
        collected_leaves: List[Leaf] = []

        def dfs(node: Node, depth: int, is_root: bool):
            if node.is_leaf:
                leaf: Leaf = node

                if leaf.keys != sorted(leaf.keys):
                    raise ValueError("Leaf keys are not sorted")

                if len(leaf.keys) != len(leaf.values) or len(leaf.keys) != len(leaf.names):
                    raise ValueError("Leaf arrays have inconsistent lengths")

                if not is_root:
                    if len(leaf.keys) < MIN_KEYS_LEAF or len(leaf.keys) > MAX_KEYS:
                        raise ValueError("Leaf occupancy invariant violated")
                else:
                    if len(leaf.keys) > MAX_KEYS:
                        raise ValueError("Root leaf overflow")

                leaf_depths.append(depth)
                collected_leaves.append(leaf)
                return

            internal: Internal = node

            if len(internal.children) != len(internal.keys) + 1:
                raise ValueError("Internal node must satisfy len(children) == len(keys) + 1")

            if internal.keys != sorted(internal.keys):
                raise ValueError("Internal keys are not sorted")

            if not is_root:
                if len(internal.children) < MIN_CHILDREN_INTERNAL or len(internal.children) > MAX_CHILDREN:
                    raise ValueError("Internal occupancy invariant violated")
            else:
                if len(internal.children) < 2 or len(internal.children) > MAX_CHILDREN:
                    raise ValueError("Root internal node has invalid number of children")

            expected_keys = [self._first_key_of_subtree(internal.children[i]) for i in range(1, len(internal.children))]
            if internal.keys != expected_keys:
                raise ValueError("Internal separator keys are inconsistent")

            for child in internal.children:
                dfs(child, depth + 1, False)

        if self.root.is_leaf:
            leaf: Leaf = self.root
            if len(leaf.keys) != len(leaf.values) or len(leaf.keys) != len(leaf.names):
                raise ValueError("Root leaf arrays have inconsistent lengths")
            if leaf.keys != sorted(leaf.keys):
                raise ValueError("Root leaf keys are not sorted")
            return True

        dfs(self.root, 1, True)

        if len(set(leaf_depths)) != 1:
            raise ValueError("Not all leaves are on the same depth")

        if collected_leaves:
            for i in range(len(collected_leaves) - 1):
                if collected_leaves[i].next is not collected_leaves[i + 1]:
                    raise ValueError("Leaf next pointers are inconsistent")
            if collected_leaves[-1].next is not None:
                raise ValueError("Last leaf must have next = None")

        return True


    def print_all_asc(self):
        leaf = self._leftmost_leaf()

        print("All records (asc):")
        while leaf is not None:
            for k, original_name, v in zip(leaf.keys, leaf.names, leaf.values):
                print(f"{original_name} [id={k[2]}] -> {v}")
            leaf = leaf.next
