# Ten gateway checks passed. The canary still accepted a staging token.

A request with a valid API key tells us the gateway recognizes that key. What happens when a client presents a correctly signed JWT meant for a **different service**?

In this demo the canary accepts the staging token and rejects its own. All ten gateway checks still pass. A two-request test catches the mix-up. Then a GitHub check asks a second question — **did the coding agent run that test on the code it pushed?**

This is a synthetic example inspired by [Parthiban Rajasekaran’s article on verification](https://devops.com/the-bottleneck-isnt-coding-anymore-its-verification/). His [original gateway](https://github.com/ParthibanRajasekaran/gateway-microservice/tree/d0c718149847cdc213c58cb234774a84b3ae95e6) uses API keys. This fork’s demo adds the JWT route and deliberately introduces the mismatch in a local fixture. The [original project guide](UPSTREAM.md) covers the API-key gateway.

## 1. Catch the wrong audience

The JWT `aud` claim names the intended recipient. The [test](https://github.com/ElliotGardiner/gateway-microservice/blob/0b9b2a68a4f35681b4e626dc12a9bc07a7854ec2/demo/contract.py) sends two requests through NGINX to FastAPI at `/demo/canary`. Both tokens use the same temporary signing key, issuer, subject and expiration. Only the audience changes.

| Token audience | Expected | With the mismatch | After the fix |
| --- | --- | --- | --- |
| `price-canary` | Accept | 401 | 200 |
| `price-staging` | Reject | 200 | 401 |

![Terminal excerpt showing 10 of 10 baseline checks passing, then both canary assertions failing](docs/audience/failure.png)

The original checks exercise the API-key route. They never ask whether a staging token works on the canary. The negative case matters because a service that accepts **every** audience would also pass a test that only sends the correct token.

## 2. Fix the service and keep the test unchanged

The [mismatch fixture](https://github.com/ElliotGardiner/gateway-microservice/blob/0b9b2a68a4f35681b4e626dc12a9bc07a7854ec2/demo/mismatch.json) assigns the canary the wrong audience. The [corrected configuration](https://github.com/ElliotGardiner/gateway-microservice/blob/0b9b2a68a4f35681b4e626dc12a9bc07a7854ec2/demo/audiences.json) changes one value.

```diff
-  "canary": "price-staging",
+  "canary": "price-canary",
```

The test defines its own expected audiences. Reading them from the service configuration would let the same typo change both the implementation and the answer key.

![Terminal showing dev, QA, canary and prod each returning 200 for its own token and 401 for staging](docs/audience/all.png)

All four environments are simulated locally on one FastAPI process. No request goes to a deployed service.

## 3. See why a score of 100 can still fail

The test checks HTTP responses. CodeTelemetry’s Grader records whether `make test-jwt-audience-canary` succeeded. The [GitHub PR gate](https://codetelemetry.com/docs/integrations/github-pr-gate) checks the linked session for fresh evidence on the pushed commit. Its workflow never checks out or executes PR code.

| Demo PR | What the session recorded | Score | GitHub check |
| --- | --- | ---: | --- |
| [#1 · Failed](https://github.com/ElliotGardiner/gateway-microservice/pull/1) | The canary accepted staging. | 66.7 | [Failed](https://github.com/ElliotGardiner/gateway-microservice/actions/runs/50214145768/job/154865724885) |
| [#2 · Skipped](https://github.com/ElliotGardiner/gateway-microservice/pull/2) | Lint and unit tests passed. The audience test never ran. | 66.7 | [Failed](https://github.com/ElliotGardiner/gateway-microservice/actions/runs/50214147901/job/154865739085) |
| [#3 · Stale](https://github.com/ElliotGardiner/gateway-microservice/pull/3) | The test passed, then auth code changed. | 100 | [Failed](https://github.com/ElliotGardiner/gateway-microservice/actions/runs/50214151819/job/154865749129) |
| [#4 · Fresh](https://github.com/ElliotGardiner/gateway-microservice/pull/4) | All required checks passed on the clean commit before push. | 100 | [Passed on rerun](https://github.com/ElliotGardiner/gateway-microservice/actions/runs/50214554846/job/154867989251) |

**PR #3** added a requirement for the token’s subject after the audience test passed. The gate reported that the test “last passed before the final edit, so the pushed code was not tested.”

![GitHub Actions showing the stale PR failing at Ask CodeTelemetry for the verdict](docs/audience/stale.png)

**PR #4** initially failed verification too. The successful rerun recorded the same commit hash and clean Git status on both sides of the required tests, followed by a push of that commit.

![GitHub Actions showing the successful validation job for the corrected canary](docs/audience/fresh.png)

The screenshots show GitHub run numbers. The table links to the corresponding PRs and jobs. A local OpenTelemetry recorder grouped real commands from one coding task into four demo sessions. GitHub ran the live gate using Grader v5. Its rule applies across this repository and checks the final observed edit, including changes outside auth files.

## Run it locally

Use Git, Docker with Compose v2.20.2+ and Make. A full clone includes the [pinned demo revision](https://github.com/ElliotGardiner/gateway-microservice/tree/0b9b2a68a4f35681b4e626dc12a9bc07a7854ec2). The targets on main extract it locally. Run one demo at a time.

```sh
git clone https://github.com/ElliotGardiner/gateway-microservice.git
cd gateway-microservice
FIXTURE=mismatch make jwt-up
make jwt-baseline
make test-jwt-audience-canary
```

Expect the last command to fail. Reload the corrected configuration and repeat.

```sh
make jwt-up
make jwt-baseline
make test-jwt-audience-all
make test-jwt-audience-canary
make jwt-down
```

These commands reproduce the HTTP results. To review the recorded gate decisions, use the job links above. GitHub may require sign-in for detailed logs.

## Would better instructions help?

The [agent instructions](https://github.com/ElliotGardiner/gateway-microservice/blob/0b9b2a68a4f35681b4e626dc12a9bc07a7854ec2/AGENTS.md) ask the agent to rerun the checks after edits. To measure the effect, group auth PRs by instruction revision. For each group, divide the number missing fresh, successful audience evidence at first human review by all auth PRs reaching first human review. Count each PR once.

These four examples were chosen to exercise different outcomes. At capture, zero had reached human review, so the rate was undefined.
