# Public demonstration hosting

[Live application](https://harshini-003.github.io/Veyora/) · [Sample workspace](https://harshini-003.github.io/Veyora/workspace/) · [Forecast Lab](https://harshini-003.github.io/Veyora/workspace/?section=forecast-lab) · [Public source repository](https://github.com/Harshini-003/Veyora)

GitHub Pages is the selected no-card host for VEYORA's public portfolio demonstration. GitHub includes Pages with public GitHub Free repositories. The public profile is a Next.js static export, built from the same Celestial Noir source as the full stack. It needs no deployed API, database, or background worker. [GitHub Pages eligibility](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) · [Next.js static export](https://nextjs.org/docs/app/guides/static-exports)

The public edition provides interactive filters on precomputed synthetic analytics, two saved forecast horizons with model comparisons and uncertainty, RFM cluster summaries, inventory and revenue analysis, seasonal results, replenishment actions, a browser-calculated stock scenario, and a downloadable demand CSV. It uses synthetic Celestial Retail data only. Account, upload and live training controls belong to the full edition. Public hosting provisions no MySQL, Redis, Celery or SMTP services.

## Maintenance

1. Run `python scripts/build_demo_snapshot.py` in the project Python environment after changing the synthetic generator or forecasting methodology. Review the resulting synthetic-only JSON before committing.
2. Build `apps/web` with `NEXT_PUBLIC_VEYORA_STATIC_DEMO=1` and `NEXT_PUBLIC_VEYORA_BASE_PATH=/Veyora`. The default build configuration continues to use Next.js with the FastAPI rewrite.
3. Dispatch the **Publish public sample workspace** workflow from `main`. It regenerates the synthetic snapshot, lints and builds the site, and tests the exported files in a browser before uploading the Pages artifact. Verify the deployed URL in a fresh browser after the workflow succeeds.
4. To restore a known-good static release, create a normal commit restoring the desired source and its matching sample snapshot, and dispatch the workflow again. Preserve Git history.

## Full deployment alternatives

- An existing authorized Linux host with Compose and HTTPS can run the complete edition and retain MySQL, Redis, Celery and a durable shared volume. Use [the full deployment plan](FINAL_DEPLOYMENT_PLAN.md).
- Railway Free documents no payment card, up to three services, one volume, a per-service RAM ceiling and monthly resource usage credits. The existing five-service Compose layout exceeds its service count. [Railway Free](https://docs.railway.com/pricing/free-plan)
- Vercel Hobby can host a qualifying personal frontend. Durable backend services and Vercel account reauthorization would still be separate. [Vercel Hobby](https://vercel.com/docs/plans/hobby)
- Hugging Face documents that creating compute Spaces requires a paid plan even where CPU Basic hardware has no hourly charge. Its static option is another candidate. [Spaces hardware](https://huggingface.co/docs/hub/spaces-overview)

The [M5 evaluator](M5_EVALUATION.md) is available for authorized data acquisition. Actual M5 metrics remain pending those input files. The UCI evaluation uses its own retail workbook and is not part of the public demo snapshot.
