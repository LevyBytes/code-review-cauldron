# Scientific computing language rules

Rule pages for numerical and statistical languages. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing Julia code for type instability, method ambiguity or piracy, @inbounds safety, nothing versus missing, task data races or eval of input. [Julia](julia.md).
- Open when reviewing R scripts or R Markdown for vector recycling, && on vectors, tidy evaluation quoting, scope leaks, loop-grown data frames or package imports. [R](r.md).
- Open when reviewing MATLAB function structure, arguments blocks and input contracts, names that shadow built-ins, comments, or dead code and diff hygiene. [MATLAB structure and contracts](matlab-structure-and-contracts.md).
- Open when reviewing MATLAB indexing and implicit expansion, integer and NaN arithmetic, error identifiers, global and persistent state, containers, preallocation, file I/O, eval or version compatibility. [MATLAB arrays, numerics and runtime](matlab-arrays-numerics-and-runtime.md).
