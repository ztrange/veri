# Plan for #6014 — veri has a logo, shown at the top of its README

- [x] LG1: `docs/logo.svg` holds exactly the SVG the issue gives, character for character (a 32×32 dark tile, a red first stroke and a green second stroke): one small case reads the file and checks that it equals that source, parses as XML, has the root `svg` with `viewBox="0 0 32 32"`, and references no external resource (the `xmlns` namespace declaration is not a reference) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] LG2: `README.md` shows the mark above its `# veri` heading with an HTML `<img>` tag, not Markdown image syntax, whose `src` is the relative path `docs/logo.svg`, whose `alt` is `veri` and whose `width` is set: one small case reads the README and also checks that the `src` names a file that exists ⟦criterion 2⟧
