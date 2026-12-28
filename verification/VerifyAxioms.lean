-- Portable axiom / statement / model check for
-- `Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern`.
-- Run inside the cslib-frontier checkout (commit f0eaf35eb76b91b54f5f62da8358e3f423a724d5)
-- via `lake env lean <path>/VerifyAxioms.lean`. Writes `splay_cases.txt` to the
-- current working directory; then run `check_splay_diff.py` on it.

import CslibFrontier.DataStructure.SplayTree.PatternLinear

open Cslib.DataStructure.SplayTree
open Cslib.PermutationPattern
open Cslib.DataStructure.SearchTree (elements Ordered)

-- 1. Kernel axiom audit for the main theorem and its two companion linear bounds
#print axioms Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern
#print axioms Cslib.DataStructure.SplayTree.exists_splayStrategy_linear_of_avoidsPattern
#print axioms Cslib.DataStructure.SplayTree.exists_splay_traversal_linear

-- 2. Exact statement / quantifier-order check against the ASTRA notes 106.1 transcription
--    (fails to elaborate if any hypothesis, quantifier order, or cost metric differs).
example (s : ℕ) :
    ∃ C : ℕ, ∀ (π : Equiv.Perm (Fin s)) {α : Type*} [LinearOrder α]
      (t : BinaryTree α) (xs : List α),
      Ordered t → (∀ x ∈ xs, x ∈ elements t) → xs.length = (elements t).card →
      AvoidsListPattern π xs →
      splaySeqRotations xs t + xs.length ≤ C * xs.length := by
  obtain ⟨C, hC⟩ := exists_splaySeqRotations_le_of_avoidsPattern s
  exact ⟨C, fun π {α} _ t xs ht hxs hlen hav => (hC π t xs ht hxs hlen hav).1⟩

example (s : ℕ) :
    ∃ C : ℕ, ∀ (π : Equiv.Perm (Fin s)) {α : Type*} [LinearOrder α]
      (t : BinaryTree α) (xs : List α),
      Ordered t → (∀ x ∈ xs, x ∈ elements t) → xs.length = (elements t).card →
      AvoidsListPattern π xs →
      splaySeqRotations xs t ≤ C * xs.length := by
  obtain ⟨C, hC⟩ := exists_splaySeqRotations_le_of_avoidsPattern s
  exact ⟨C, fun π {α} _ t xs ht hxs hlen hav => (hC π t xs ht hxs hlen hav).2.1⟩

-- Specialize strictly to keys in Nat with the ordinary linear order (no exotic typeclass instance)
example (s : ℕ) :
    ∃ C : ℕ, ∀ (π : Equiv.Perm (Fin s)) (t : BinaryTree Nat) (xs : List Nat),
      Ordered t → (∀ x ∈ xs, x ∈ elements t) → xs.length = (elements t).card →
      AvoidsListPattern π xs →
      splaySeqRotations xs t + xs.length ≤ C * xs.length := by
  obtain ⟨C, hC⟩ := exists_splaySeqRotations_le_of_avoidsPattern s
  exact ⟨C, fun π t xs ht hxs hlen hav => (hC π t xs ht hxs hlen hav).1⟩

-- 3. Computational sanity checks of the splay model itself
def chain5 : BinaryTree Nat :=
  .node 1 .nil (.node 2 .nil (.node 3 .nil (.node 4 .nil (.node 5 .nil .nil))))

-- splay(1) on right chain 1..5: root already 1 -> 0 rotations
#eval (splay 1 chain5).rotations
-- splay(5) on right chain 1..5: depth 4 -> 4 rotations, root 5 with left 2(left 1, right 4(left 3))
#eval (splay 5 chain5).rotations
#eval (splay 5 chain5).tree
#eval ((splay 5 chain5).tree ==
  ((.node 5 (.node 2 (.node 1 .nil .nil) (.node 4 (.node 3 .nil .nil) .nil)) .nil) : BinaryTree Nat))

-- access sequence [1,2,3,4,5]: expected per-step rotations [0,1,1,1,1], total 4, splaySeqCost 5
#eval ((splaySeq [1, 2, 3, 4, 5] chain5).2.map SplayResult.rotations)
#eval splaySeqRotations [1, 2, 3, 4, 5] chain5
#eval splaySeqCost [1, 2, 3, 4, 5] chain5

def keysOf : BinaryTree Nat → List Nat
  | .nil => []
  | .node a l r => keysOf l ++ [a] ++ keysOf r

def sortedB : List Nat → Bool
  | [] => true
  | [_] => true
  | a :: b :: t => decide (a < b) && sortedB (b :: t)

def isOrderedB (t : BinaryTree Nat) : Bool := sortedB (keysOf t)

def shapes : List (BinaryTree Nat) :=
  [ .nil
  , .node 0 .nil .nil
  , .node 2 (.node 1 (.node 0 .nil .nil) .nil) (.node 4 (.node 3 .nil .nil) (.node 5 .nil .nil))
  , chain5
  , .node 3 (.node 1 (.node 0 .nil .nil) (.node 2 .nil .nil)) (.node 4 .nil (.node 5 .nil .nil))
  ]

def testSplayShape (t : BinaryTree Nat) : Bool :=
  (keysOf t).all fun x =>
    let r := splay x t
    (rootKey r.tree == some x) &&
    (elements r.tree == elements t) &&
    isOrderedB r.tree

#eval shapes.all testSplayShape

def perms6 : List (List Nat) :=
  (List.range 6).foldl (fun acc _ =>
    acc.flatMap fun p => (List.range 6).filterMap fun j =>
      if p.contains j then none else some (p ++ [j])) [[]]

#eval perms6.length
#eval perms6.all fun xs =>
  shapes.all fun t =>
    let res := (splaySeq xs t).1
    elements res == elements t && isOrderedB res

-- Export test vectors for differential testing against an independent Python pointer-based Splay
def insertB (x : Nat) : BinaryTree Nat → BinaryTree Nat
  | .nil => .node x .nil .nil
  | .node a l r =>
    if x < a then .node a (insertB x l) r
    else if a < x then .node a l (insertB x r)
    else .node a l r

def lcg (s : Nat) : Nat := (s * 1103515245 + 12345) % 2147483648

def toSexp : BinaryTree Nat → String
  | .nil => "nil"
  | .node a l r => s!"({a} {toSexp l} {toSexp r})"

def genKeys (seed : Nat) : Nat → List Nat → List Nat
  | 0, acc => acc
  | k + 1, acc =>
    let s := lcg seed
    let x := s % 40
    if acc.contains x then genKeys (s + 1) k acc else genKeys (s + 1) k (x :: acc)

def genCases (k : Nat) (seed : Nat) : List String :=
  match k with
  | 0 => []
  | n + 1 =>
    let ks := genKeys (seed + k * 104729) 12 []
    let t := ks.foldl (fun acc x => insertB x acc) .nil
    let sz := ks.length
    let lines := (List.range 3).map fun j =>
      let xs := (List.range sz).map fun i =>
        let s := lcg (seed + k * 31 + j * 9973 + i * 131)
        ks[s % sz]!
      let res := (splaySeq xs t).2
      let rots := String.intercalate "," (res.map (fun r => toString r.rotations) ++ [toSexp (splaySeq xs t).1])
      s!"{toSexp t}\n{String.intercalate " " (xs.map toString)}\n{rots}"
    lines ++ genCases n (seed + 12345)

#eval IO.FS.writeFile "splay_cases.txt" (String.intercalate "\n" (genCases 500 20261228))
