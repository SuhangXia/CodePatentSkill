# 使用示例

离线保守版：

```bash
CodePatentSkill run --repo . --module src/entropy_model.py --mode offline --version conservative --output outputs/disclosure_offline
```

混合模式检索计划：

```bash
CodePatentSkill run --repo . --module src/entropy_model.py --mode hybrid --version standard --redaction high --output outputs/disclosure_hybrid
```

仅做安全检查：

```bash
CodePatentSkill security-check --repo . --module src/entropy_model.py --output outputs/security
```

导出 Word：

```bash
CodePatentSkill run --repo . --module src/entropy_model.py --mode offline --version standard --word --output outputs/disclosure_word
```

仅生成附图包：

```bash
CodePatentSkill diagrams --repo . --module src/entropy_model.py --style patent --format mmd,svg,dot --output outputs/diagrams
```
