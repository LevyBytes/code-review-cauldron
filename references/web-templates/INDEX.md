# Web template rules

Rule pages for server-side and component template languages. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing Jinja templates for |safe and Markup misuse, tojson in attributes, dynamic includes, undefined values, macro context or whitespace control. [Jinja](jinja.md).
- Open when reviewing ERB templates for Rails escaping versus plain ERB, raw and html_safe, JSON in script tags, render selection or trim modes. [ERB](erb.md).
- Open when reviewing EJS, Liquid or Nunjucks templates, where each engine's escaping, template trust and partial scope differ. [EJS, Liquid and Nunjucks](ejs-liquid-and-nunjucks.md).
- Open when reviewing Handlebars or Mustache templates for triple-brace output, dynamic partials, helper name collisions, context depth or includeZero. [Handlebars and Mustache](handlebars-and-mustache.md).
- Open when reviewing Pug templates for unescaped !{} output, &attributes spreads, script data serialization, compile-option injection, blocks and mixins or accessibility. [Pug](pug.md).
- Open when reviewing Haml or Slim templates for unescaped != and == output, escape settings, embedded Ruby trust or indentation-driven nesting. [Haml and Slim](haml-and-slim.md).
- Open when reviewing FreeMarker templates for missing auto-escaping, ?no_esc, ?new() and ?api injection, missing-value defaults or locale formatting. [FreeMarker](freemarker.md).
- Open when reviewing Astro components for server data leaking to islands, client directives, server islands, set:html, script processing or scoped styles. [Astro](astro.md).
