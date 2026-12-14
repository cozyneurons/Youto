## Summary

<!-- Briefly describe what this PR changes and why. -->

## Type of Change

- [ ] `feat`: New feature
- [ ] `fix`: Bug fix
- [ ] `docs`: Documentation only
- [ ] `refactor`: Code refactoring (no functional change)
- [ ] `chore` / `ci`: Tooling, dependencies, or CI/CD

## Related Issue / Docs

<!-- Link issue (#123) or SDLC/design doc if applicable. -->

## Verification Checklist

- [ ] Backend tests pass (`cd backend && pytest tests/ -v`)
- [ ] Frontend lint & typecheck pass (`cd frontend && npm run lint && npx tsc --noEmit`)
- [ ] Frontend production build succeeds (`cd frontend && npm run build`)
- [ ] Database migrations reviewed (if models changed: `upgrade` and `downgrade` verified)
- [ ] No secrets, `.env` files, or debug artifacts included
- [ ] Documentation updated (`README.md` / `docs/`) if behavior or env vars changed
