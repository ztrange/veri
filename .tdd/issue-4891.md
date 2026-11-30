# Plan for #4891 — verify-pin refuses every Vitest test id with a space in its name, bailing the run as no-verdict

- [ ] A pin id `<file>::<describe> > <title>` naming a Vitest case that file defines under that describe is judged, its spaces, parentheses, `?` and `=` included ⟦criterion 1⟧
- [ ] Python pin ids `path::test_x`, `path::TestClass::test_x` and `path::test_x[a-b]` over files defining them are still judged ⟦criterion 4⟧
- [ ] A pin id whose case, or any describe in its chain, the file does not define is refused with exit 2, no verifier launched ⟦criterion 2⟧
- [ ] A pin id spanning two lines is refused with exit 2, even when its first line names a real case ⟦criterion 3⟧
