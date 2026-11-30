import DegDiam.Statements
import Proofs.bridge

-- The vertices in lexicographic order are the two-element subsets of five points.
-- Disjoint subsets are adjacent.
theorem DegDiam.petersen : DegDiam.petersen.Statement :=
  DegDiam.bridge [[7, 8, 9], [5, 6, 9], [4, 6, 8], [4, 5, 7], [2, 3, 9], [1, 3, 8], [1, 2, 7], [0, 3, 6], [0, 2, 5], [0, 1, 4]] 3 2 (DegDiam.ok_of_okAll (by decide +kernel))
