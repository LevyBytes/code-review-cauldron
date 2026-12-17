# Systems and GPU language rules

Rule pages for systems languages, GPU kernels and shaders. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing C code for allocation and free pairing, leaks on error paths, unchecked realloc, buffer overflows or unsafe string functions. [C](c.md).
- Open when reviewing C++ code for raw new and delete, smart pointer choice, RAII, standard algorithms, auto copies, catch-all handlers or const correctness. [C++](cpp.md).
- Open when reviewing Rust code for lifetime soundness, unwrap in library paths, unsafe blocks without safety comments, locks across await, cancellation safety or macro hygiene. [Rust](rust.md).
- Open when reviewing Zig code for dangling slices, illegal behavior in release-fast builds, allocator and errdefer cleanup, catch unreachable or C interop layouts. [Zig](zig.md).
- Open when reviewing Nim code for unsafe pointers and views, range and enum conversions, broad except, template argument re-evaluation or importc mismatches. [Nim](nim.md).
- Open when reviewing CUDA or HIP kernels for launch error checks, divergent __syncthreads, non-sync warp intrinsics, races, index bounds or stream ordering. [CUDA and HIP](cuda-and-hip.md).
- Open when reviewing GLSL, HLSL, WGSL or Metal shaders for precision, NaN-producing math, derivative sampling, binding layouts, compute barriers or vendor extensions. [Shaders](shaders.md).
