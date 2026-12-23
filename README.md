# makefun-slitherlink-solver

Exact Slitherlink solver in pure Python 3.13 (standard library only), entered in
make.fun's *Slitherlink Blitz: Fastest Exact Solver Wins* bounty.

## Protocol

The grader runs `python3 -P -s main.py` with no argument: the program reads the
one puzzle from `/input/<id>.in` and writes the loop to `/output/<id>.out`.
Locally, `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` replace those directories
(the `process` driver of the kit's `grade-local`), and an explicit file argument
prints the answer to stdout instead.

Input: first line `R C`, then `R` lines of `C` characters (`.` blank,
`0`-`3` clue). Output: `2R+1` lines, horizontal-edge row first:
`C` chars of `-`/`.` for horizontal rows, `C+1` chars of `|`/`.` for vertical rows.

## Approach

- Constraint propagation over clues (exactly *k* edges on) and grid vertices
  (degree 0 or 2), with a union-find that forbids closing a loop while other
  edges are still unknown.
- Depth-first search with a trail/undo log, branching on the edge of the
  tightest constraint, preferring to extend a drawn path.

## Local results

- Kit grader (`grade-local --driver process`, Python 3.13): 100/100 on the three
  public examples.
- 120 random puzzles (3x3 to 20x20) verified by an independent checker.

MIT licensed (see `LICENSE`).
