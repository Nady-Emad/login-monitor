# Technical report outline (at most 8 pages) - D4

Write it in your own words and with your own screenshots and numbers.

1. **Problem and users** (half a page) - who watches the login attempts, why failed-login bursts matter, what the service does.
2. **System architecture** - the diagram from `docs/diagrams/` and two sentences per component.
3. **Stages 1 to 4** - for each: what was built, the main steps (refer to the README/INSTALL files), one screenshot as evidence.
   * Stage 1: `systemctl status`, browser at `localhost:8081`.
   * Stage 2: `docker ps`, network/volume, data after container removal.
   * Stage 3: `kubectl get pods`, deleted Pod replaced, scale to 4.
   * Stage 4: diagram, `/whoami` showing the VM address, data after deleting all Pods.
4. **Comparison** - Table 7 with the team's own measurements (see `measurements/MEASUREMENT_GUIDE.md`), followed by a
   short discussion: where each model is simplest, fastest, heaviest, most resilient, and why the hybrid exists.
5. **Problems encountered and how they were resolved** - real ones (for example: `pg_hba.conf` entry, image not loaded into minikube, port clash).
6. **Individual contributions, references and statement on the use of AI tools.**

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|----|------------|------------|--------|
| Time to start the service | | | | |
| Disk space used | | | | |
| Memory used when idle | | | | |
| Behaviour when the application is stopped | | | | |
| Effort to run four copies of the application | | | | |

Limitations worth stating: single machine (no real node failure), source IP seen through port-forward is a proxy address,
measurements are from one laptop, the lab password is synthetic.
