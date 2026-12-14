---
name: git-workflow
description: Flujo de trabajo Git/GitHub de RecetIA — issues, ramas, commits identificables humano/agente, PRs, code review por agente y merge por el director.
---
# Skill: flujo Git de RecetIA

```bash
gh issue create -t "feat: ..." -b "..." -l feature          # 1. issue
git switch -c feat/<tema> main                               # 2. rama
git commit -m "feat(agents): ... [agent:developer]" \
  -m "Refs #<n>" -m "Co-Authored-By: Claude <noreply@anthropic.com>"   # 3. commit de agente
gh pr create -t "feat: ..." -b "Closes #<n> ..." -B main     # 4. PR
gh pr review <pr> --comment -b "✅ Aprobado ..."              # 5. review (agente reviewer)
gh pr merge <pr> --merge --delete-branch                     # 6. merge (director humano)
```

## Identificación de autoría
| Autor | Convención |
|-------|------------|
| Humano (director) | sufijo `[human]`, sin trailer de co-autoría |
| Agente | sufijo `[agent:<rol>]` + `Co-Authored-By: Claude` |

Etiquetas de issues/PRs: `feature`, `bug`, `docs`, `test`, `ci`, `agent`, `human`.
