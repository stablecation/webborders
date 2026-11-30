## Summary

<!-- What does this change and why? Link the issue: "Closes #123". -->

## Type of change

- [ ] New service adapter
- [ ] Bug fix
- [ ] Feature
- [ ] Documentation
- [ ] Methodology change (thresholds, validators, wording)

## Checklist

- [ ] Tests added or updated; `pytest` (backend, agent) and `yarn test` (frontend) pass locally
- [ ] `python scripts/render_contributor_tasks.py --check` passes if tasks changed
- [ ] No fabricated or sample data is shown to users
- [ ] User-facing wording describes observations, not causes
- [ ] Community and datacenter results stay separate
- [ ] No volunteer IP addresses or secrets are logged, stored or exposed
- [ ] Documentation updated (README, docs/, METHODOLOGY) where behaviour changed

### For adapters

- [ ] Output of `webborders-agent check --service <slug>` pasted below
- [ ] Link showing automated access to the target is permitted

```
<check output>
```
