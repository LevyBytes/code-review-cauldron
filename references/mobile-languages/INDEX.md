# Mobile platform language rules

Rule pages for Apple and HarmonyOS app languages. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing Swift code for force unwraps, retain cycles, error handling, actor isolation and Sendable values, or SwiftUI state and lifecycle. [Swift language and SwiftUI](swift-language-and-swiftui.md).
- Open when reviewing Swift code that uses SwiftData or Core Data, HealthKit, StoreKit purchases, Combine, networking, web views and deep links, unsafe pointers or tests. [Swift data, networking and security](swift-data-networking-and-security.md).
- Open when reviewing Objective-C or Objective-C++ code for ARC ownership, block captures and timers, property attributes, initializers, nil and NSNull, or Foundation collection, string and range bugs. [Objective-C ownership and objects](objective-c-ownership-and-objects.md).
- Open when reviewing Objective-C code for protocol and selector calls, categories and swizzling, Core Foundation bridging, NSError contracts, queues and main-thread UI, KVO, secure decoding or tests. [Objective-C runtime and concurrency](objective-c-runtime-and-concurrency.md).
- Open when reviewing HarmonyOS ArkTS components for state decorators, lifecycle cleanup, build method side effects, LazyForEach keys or resource references. [ArkTS](arkts.md).
