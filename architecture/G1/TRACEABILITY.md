# G1 V2.0 Traceability
| V2.0 area | Architecture | Primary implementation |
|---|---|---|
| M1 CAD/boundaries/holes/multiple regions | CAD adapter, Region/Boundary, validate_boundary | WorkBuddy app + engine geometry |
| M2 reference learning/style binding | SourceAsset/StyleProfile, analyze_reference | WorkBuddy app + Codex engine |
| M3 stock/process/3D fit/batch nesting | FabricationSpec, generate/validate_fabrication/nest_stock | WorkBuddy app + Codex engine |
| M4 full-area paving/grades/shared seams | GenerationRun/StoneFace/Seam/Node, generate | Codex engine |
| M5 three QA gates/manual edit | QAReport, edit, invalidation | shared versioned port |
| M6 numbering/details/stats/DXF | NumberAssignment/DetailGroup/ExportArtifact | WorkBuddy app |
| §12 persistence/version/recovery | Project repository/revision/command journal | WorkBuddy app |
| §13 user flow/parameter tiers | workflow controller/UI | WorkBuddy app |
| §14 acceptance | QA harness and 120m² regression | both; user visual/use acceptance |
| §15-17 governance/final delivery | gate records/release manifest | integration lead |

Excluded: seamless base-unit generation; generated/network reference images; silent style blending; guessed vendor stock dimensions; machine score presented as human visual acceptance.
