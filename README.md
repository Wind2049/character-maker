# Character Maker

**Connect who a fictional character is, how they look, and what they might choose when the stakes change.**

Offline Agent Skill + Python CLI. Intended for writers, game and film narrative designers, character concept artists, and visual-development teams. It builds a versioned character dossier and evaluates author-specified alternatives without making claims about real people or generating imagery.

![Synthetic diagram showing a high-information head row, full-body reference responsibilities including an unmasked rear view, and evidence-linked character choices](docs/character-card.svg)

*Schematics only: external image references and a sample output card, not generated or verified visual assets.*

## Why make a character this way?

| Dimension | Input | Output |
| --- | --- | --- |
| Identity and world | Role, version, social/material rules | Bounded character design |
| Evidence and time | Source, observation, knowledge available at each stage | Traceable claims; no later knowledge imported into earlier choices |
| Values and relationships | Priorities, formation, obligations, rival interests, costs | Character-specific conflict and limits |
| Personality | Optional evidence-linked tendency / MBTI hypothesis | Explanatory language, not a prediction engine |
| Visual identity | Silhouette, face, body, clothing, materials, functional action, separate board index | Version-matched text and image-reference responsibilities |
| Situation and choice | Actual options, known/unknown premises, constraints, value tradeoffs | Eligible, conditional or blocked alternatives; visible response and uncertainty |

The central idea: appearance cannot prove motive, and a personality label does not decide what people do. Trace an actual choice through context, beliefs, independent relationships, available information and its cost.

```mermaid
flowchart TD
    W["World rules and context"] --> T["Current story stage"]
    E["Evidence and lived experiences"] --> T
    T --> V["Values and relationships"]
    T --> K["What this character knows"]
    V --> O["Scenario: alternative actions and costs"]
    K --> O
    O --> G{"Declared constraints and premises"}
    G -->|Violation| B["Blocked"]
    G -->|Unknown premise| C["Conditional"]
    G -->|Eligible| R["Compare declared value priorities"]
    R --> P["Candidate or unresolved tie"]
    P --> D["Reviewable character dossier"]
    A["Visual form and versioned board references"] --> D
```

### Text and image are complementary

```mermaid
flowchart LR
    H["Head board: identity detail"] --> J["Version-matched character"]
    F["Body board: silhouette and proportions"] --> J
    N["Narrative card: values and relationships"] --> J
    J --> S["Scene performance and visual use"]
```

A companion visual-board workflow can use high-information head references for facial identity while only the combined board's lower full-body row front and both true side views suppress the head interior, preserving the actual outer head silhouette, head-to-body ratio, body structure and costume proportions. Independent head-only and body-only reference boards and the combined upper head row are never masked. The complete rear view has **no mask at all**: keep the entire rear silhouette, full hair length, hair-bundle endpoints (including twin tails) on the torso, and back contour. A close-cropped head row cannot establish where long hair reaches on the body; the rear body view preserves that necessary evidence. The output card includes these optional companion-board guidelines. This separation can reduce conflicting instructions. It does not guarantee a model will obey an image. Character Maker uses only versioned board metadata; it neither creates those images nor copies a companion implementation. Actual reference confirmation, image reading and generation are independent steps.

## Quick start

Python 3.10+, standard library only. From the repository root:

```sh
python3 skills/character-maker/scripts/character_maker.py validate skills/character-maker/assets/floodgate-inspector.json
python3 skills/character-maker/scripts/character_maker.py card skills/character-maker/assets/floodgate-inspector.json
python3 skills/character-maker/scripts/character_maker.py evaluate skills/character-maker/assets/floodgate-inspector.json
python3 skills/character-maker/scripts/character_maker.py markdown skills/character-maker/assets/floodgate-inspector.json
python3 -B -m unittest discover -s tests -v
```

## Input and output

The fictional island inspector example is [complete and runnable](skills/character-maker/assets/floodgate-inspector.json). See [Contract v1](skills/character-maker/references/contract.md) for every required field and enumeration.

| CLI mode | Input | Output | Error |
| --- | --- | --- | --- |
| validate | Version 1 JSON | Valid structural contract. | exit 2 |
| card | Same | JSON character dossier, evidence, chronology, form/board metadata, scenario and evaluation | exit 2 |
| evaluate | Same | JSON alternatives, declared priority, states and leading candidates | exit 2 |
| markdown | Same | Human-readable dossier with visual reference metadata; no embedded images | exit 2 |

Actual example summary (output excerpt):

```json
{
  "value_priority": ["safety", "schedule"],
  "leading_candidate_ids": ["hold"],
  "decision_status": "candidate_needs_review"
}
```

The alternative channel is conditional because this character has not yet learned whether it is safe. The unchecked opening is blocked by a declared rule. The remaining candidate preserves the higher-priority value at the cost of delay. Change available information or declared constraints and the result may change. Equal leading alignments remain tied. No model or probability is used.

An invalid example deliberately adds future evidence to earlier knowledge:

```sh
python3 skills/character-maker/scripts/character_maker.py card skills/character-maker/assets/invalid-future-knowledge.json
```

Actual stderr: `Invalid contract: stage knowledge: future or interpretive evidence`. Exit 2; empty stdout.

## Agent Skill

Copy the [self-contained skill directory](skills/character-maker/) into a compatible agent's skill directory using that client's own instructions. Keep SKILL.md, script, contract and example together. No registry installation, external model access or automatic image handoff is claimed.

## Scope

The generic method adapts character-design and ensemble-character research principles: six-layer provenance, stage-bound knowledge, value/choice/cost/feedback, directed relationships, visible performance, and independent visual responsibilities. The JSON compiler and simple lexicographic candidate evaluator are a new executable implementation, not an empirical model of psychology. All bundled material is synthetic.

The CLI checks declared structure, references, limits and candidate gating. It cannot establish actual source truth, aesthetic quality, garment fit, character psychology, physical feasibility or any asset rights. It never opens image assets, calls a provider, uploads, generates, diagnoses or publishes. Missing imagery is explicit and does not block independent textual work.

## 中文简介

角色制作器让人物的外观造型、身份、世界规则、人生经历、核心价值排序、冲突、关系和当期所知形成同一份可追溯档案。人物性格倾向和 MBTI 仅作创作假设，不从脸推性格，不从类型推剧情。行为候选必须说明可选动作、限制、代价、可见表演和反例。本工具读取结构化 JSON，输出角色卡与条件化行为候选；不读图、不生图、不宣称已确认角色身份。两张流程图描述文字角色与独立图片角色板如何互补。

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
