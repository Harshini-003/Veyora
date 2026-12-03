# Public hosting decision

The complete release uses Next.js, FastAPI, MySQL, Redis and Celery. The API and worker share a durable volume for uploads, normalized data and model artifacts. The local Docker Compose release retains those services.

| Option | Fit under the no-card, no-charge requirement |
|---|---|
| Full Compose on an existing authorized Linux host | Preserves services and storage on one host. Requires an existing machine, persistent disk, authorized inbound HTTPS and a domain or approved hostname. Operating costs depend on the host owner. |
| Railway Free | Documents no payment card, monthly resource credits, up to three services, 512 MB RAM per service and one 512 MB volume. The five-service Compose stack does not fit that topology. Services stop when credits run out, and polling workers can prevent sleep. The current filesystem upload/artifact contract does not use Railway object storage. |
| Vercel Hobby + free backend | Appropriate only within Hobby terms. It can host the frontend, while backend, worker, database and durable shared data require separate infrastructure. Reauthorization is needed only if this frontend option is chosen. |
| Hugging Face Spaces | Current documentation says creating Docker or Gradio compute Spaces requires a paid plan, even though CPU Basic has no hourly hardware charge. Only a static gallery is eligible here under the stated constraints. |
| Render Free | Its free web services cannot use a persistent disk and cannot connect to standard SMTP ports. Its free database option does not preserve this MySQL architecture. |
| Oracle Cloud Free Tier | Oracle documents that most sign-ups need a credit card. It is not a reliable no-card path. |

References checked 3 December 2026. [Railway Free plan](https://docs.railway.com/pricing/free-plan) · [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview) · [Spaces storage](https://huggingface.co/docs/hub/spaces-storage) · [Render Free](https://render.com/docs/free) · [Oracle Free Tier](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm)

For the complete application, supply an authorized host and follow the [deployment plan](FINAL_DEPLOYMENT_PLAN.md). For a no-card functional portfolio demo, the candidate is one Railway Free service hosting Next.js and a bounded FastAPI synthetic demo. It would preserve the Celestial Noir interface, computed synthetic EDA and inventory, and display verified forecast results while excluding persistent accounts, private uploads, live model training and distributed jobs. Approve the reduced scope, authorize the Railway workspace, and verify the Free plan and memory budget before provisioning. A static gallery is another option if computed API interactions are not needed. Keep credentials and provider constraints in operational documentation.

Real M5 benchmark results remain unavailable until the competition files are supplied. See [M5 acquisition and evaluation](M5_EVALUATION.md).


The full Compose option has been selected. Public rollout awaits the connection details and HTTPS hostname of the authorized existing host.
