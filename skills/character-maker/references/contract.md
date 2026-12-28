# Character Maker input contract v1

The input is a single fictional-character JSON object. All listed fields are required (arrays explicitly allow empty values where noted), unknown or duplicate keys are rejected, and identifiers use 1–80 ASCII letters, digits, '_' or '-'. The CLI accepts UTF-8 files up to 1,000,000 bytes. Use the complete [synthetic example](../assets/floodgate-inspector.json) as a template.

| Field | Shape / purpose |
|---|---|
| version | integer 1 |
| identity | id, name, version, role |
| world | setting; nonempty rules and limitations arrays |
| evidence | nonempty list: id, layer, kind, source, observation, available_at (integer story order ≥0), limits |
| research | exactly six layer keys; each: status, evidence ID list, gap |
| stages | nonempty ordered list: id, order, summary, known, values, relationships, experience, personality, performance |
| visual | list of forms; see below, may be empty |
| scenario | id, stage, situation, constraints string list, unknowns evidence IDs, options list (≥2) |

Evidence layers: work, script, creator, inspiration, culture, human-context. Kinds: declared-fiction-fact, observed-action, character-claim (not objective truth), interpretation, hypothesis. Research status: reviewed, limited, unresearched, not-applicable. Reviewed requires evidence; source locations are writer-declared and not fetched. Six-layer coverage is a research checklist, not a proof of thoroughness.

Each stage order is a strictly increasing integer. Stage known is a nonempty list of evidence IDs with available_at ≤ order and kind declared-fiction-fact, observed-action or character-claim. The list describes declared character-available knowledge or claims, not an omniscient narrator. No future evidence is accepted in current stage value, relationship, experience, personality or option inference evidence.

- values: nonempty list in **explicit priority order**. Each: id, principle, formation, cost_limit, evidence IDs, counterexample.
- relationships: objects target, perspective, relation, obligation, change, evidence IDs. Use separate directed entries for each perspective if supported; do not presume reciprocity.
- experience: event, choice, cost, consequence, evidence IDs.
- personality: type (null if not-assigned, otherwise one optional four-letter MBTI hypothesis), status (hypothesis or not-assigned), driver, attention, decision, evidence IDs, limitations. No probability, psychological assessment or deterministic behavior computation from type.
- performance: ordinary, pressure, intimacy, conflict, counterexample. Use text to distinguish observed, hypothetical and unknown behavior.

Each visual form: id, stage, silhouette, face, body, clothing, materials, functional_action, limitations, dimensions list and boards list. Each dimension: name, positive numeric value, unit, basis (declared, design-estimate, world-setting). Do not label estimates as measured facts. Each board: role (head/body/main-art), asset opaque ID, status (declared-confirmed/candidate/missing), character_version, form, responsibilities unique nonempty string list. Status is a declaration. Same role cannot appear twice within one form. Version/form must match. The output includes a static visual_reference_policy metadata object: high-information head, head-interior masking only in the combined board's lower full-body front and both true side views, and unmasked complete rear view retaining hair length, hair-bundle endpoints and back contour. Independent head-only and body-only reference boards and the combined upper head row are never masked. These are optional companion-board instructions, not image validation. The software never opens or verifies images. Head/body image production and approval remain in a separately authorized visual workflow. Use missing roles and metadata status rather than claim completion.

Each scenario option: id, action, required_known evidence IDs, violates scenario-constraint labels, supports and sacrifices current-stage value IDs, evidence IDs, cost, visible_response, uncertainty. Exactly one alignment per value. Required premises must be either current-stage known IDs or explicit unknown IDs. A candidate may list unknown premises but they make it conditional, not eligible.

Output rules (no model):
- blocked if any declared hard constraint is violated; unresolved premises also reported.
- conditional if no such violation, but a required premise is not known.
- eligible otherwise. Among eligible options only, compare vectors lexicographically in the declared priority order (+1 supports, 0 neutral, −1 sacrifices). Keep all ties; no probability or automatic action. The vector is an explicit demonstration policy, not the original research method's empirical proof or a universal ethics model.
- Cost, evidence validity, semantic truth, contradictions in paraphrases, uncertainty, actual physics and image quality remain human review. Review and revise explicit priority order when evidence supports it.

`validate`: confirmation text and exit 0; `evaluate`: JSON alternatives and candidate status; `card`: JSON dossier, visual metadata and candidate evaluation. `markdown`: human-readable draft with evidence, forms and board IDs, not embedded images. Structural errors return exit 2 and stderr; no partial stdout. Output is a draft, not proof of character completeness or permission to generate.
