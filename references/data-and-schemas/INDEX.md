# Data, query and schema rules

Rule pages for SQL, ORM mappings, interface definitions and data files. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing SQL migrations, procedures or queries for destructive changes, migration locks, NULL semantics, join filters, constraints or dynamic SQL. [SQL](sql.md).
- Open when reviewing MyBatis mapper or DAO XML for ${} injection, statement IDs that drift from the interface, dynamic tag conditions or unpaged queries. [MyBatis mapper XML](mybatis-mapper-xml.md).
- Open when reviewing Prisma schema changes for relation actions, migration safety, unique and index changes, datasource and generator settings or exposed fields. [Prisma schema](prisma.md).
- Open when reviewing GraphQL schemas or operations for breaking changes, nullability, unbounded lists, deprecated selections or sensitive fields. [GraphQL](graphql.md).
- Open when reviewing .proto files for reused field numbers, reserved names, enum zero values, RPC design or Any on untrusted input. [Protocol Buffers](protobuf.md).
- Open when reviewing Thrift IDL for reused field IDs, required fields, renamed methods, oneway changes or positional enum values. [Thrift](thrift.md).
- Open when reviewing Cap'n Proto schemas for moved ordinals, widened fixed-width fields, changed defaults, union moves or missing type IDs. [Cap'n Proto](capnp.md).
- Open when reviewing JSON, JSON5 or JSONC files that no specific page covers, where only misspelled keys are checked. [JSON](json.md).
- Open when reviewing YAML files that no specific page covers, such as Compose or Kubernetes manifests, for misspelled keys. [YAML](yaml.md).
