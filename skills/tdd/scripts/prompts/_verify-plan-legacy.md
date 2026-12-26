This plan replaces untested code: its spec carries a `## Legacy` section, or a step lists
`⟦phases: seam,surround⟧`. Each region of that code gets a group of steps, in this order: a
`⟦phases: seam,surround⟧` step that pins the region with black-box tests driven through a seam;
`⟦replacement⟧` Red/Green steps that create a new component beside it using TDD; a
`⟦phases: migrate, contract-b⟧` step that moves the callers and deletes the region; and a
`⟦retire-pins⟧` step that deletes the pins. A region is a file and a symbol or line range; a seam
is a command or callable outside the region that drives it without editing it, such as an
entry-point CLI, an exported function or an HTTP handler.

Three checks apply to each `⟦phases: seam,surround⟧` step:

- REJECT such a step that names no region: no file with a symbol or line range.
- REJECT such a step that names no seam.
- REJECT such a step whose seam lies inside its own region: a test driving it would reach in
  rather than wrap the region from outside.

Four more checks keep the component test-first and the old behaviour in place:

- REJECT a `⟦replacement⟧` step that asks for a case of code that already exists: each of its
  cases must be seen failing before the code that passes it is written.
- REJECT a `⟦replacement⟧` step that carries `⟦passes-at-base⟧`.
- REJECT a `⟦replacement⟧` step whose component is the old code moved or renamed, not newly
  created.
- REJECT a step that changes the region's behaviour before that region's `⟦retire-pins⟧` step: the
  pins stay unchanged and green until then.
