# AI Use Disclosure

This file cites generative AI use on the QuoteLens project, as the INST347 syllabus requires:
the specific tool and the prompts used. Each team member adds their own entries.

## Hugo Maciel Fraga: backend starter (PR #4)

- **Tool:** Claude Code, using the Claude Opus 5.5 model (Anthropic)
- **Date:** October 31, 2026
- **Used for:** project work in pull request #4

### What Claude Code produced

- All code, tests and configuration in `api/`, plus `.gitignore`
- `api/README.md` and the commit message and description for PR #4
- The commands used to install local tools, and the local test runs

### Azure and GitHub setup done with Claude Code

- Created the `quotelens-rg` resource group and gave teammates Contributor access
- Registered the Cognitive Services provider and created the budget alert
- Created the GitHub Project board and its first task cards

### Prompts

Edited for clarity and grammar; the meaning is unchanged. The homework text is summarized, and
teammate email addresses and the prototype link are left out.

1. "QuoteLens is in my GitHub. Here is the assignment: [full text of Individual Homework: Project
   Kickoff & Semester Planning]. Tell me what you can do based on it. We are using Azure services,
   and we have a prototype: [prototype link]."
2. "Go ahead and start. Do not list Claude as a co-author." This approved the plan Claude Code
   gave in reply to prompt 1: build the Azure Functions backend and the Cosmos DB data model,
   with extraction mocked.
3. "Use the Azure for Students subscription, and add my teammates as contributors. Tell me what
   you need from them."
4. "[three teammate email addresses]"
5. "Read the final proposal in my Downloads folder. For tracking and communication, set up a
   GitHub Projects board."
6. "Add an AI use disclosure, either in the README or in a separate file." This prompt led to
   this file, which Claude Code also drafted.

### Checks and responsibility

The code passed 23 automated tests, including runs against the local Cosmos DB emulator, and
the full flow ran on a local Functions host. It has not been deployed to Azure. Teammate review
of PR #4 is still pending. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: sample quotes, excluded status, Cosmos identity, board (Nov 12)

- **Tool:** Claude Code, using the Claude Opus 5.5 model (Anthropic)
- **Date:** November 12, 2026
- **Used for:** PR #5 (sample quotes), the backend changes stacked on PR #4, and the task board

### What Claude Code produced

- Found Hugo's January 2025 vanity quotes in his Gmail, redacted his name, phone and email,
  printed the two email quotes to PDF, and ran Azure Document Intelligence on them (PR #5)
- Resolved PR #4's `.gitignore` merge conflict
- The `excluded` service status, effective price per sq ft, exclusion flags, Cosmos sign-in with
  the Function App's managed identity, the tests for them, and the README updates
- The status review of every teammate's branch and the task board updates
- Saving original PDFs to Blob Storage and the owner-only, short-lived link to reopen them
- Deployed the backend to Azure with a setup script Hugo ran, and started the Entra External ID
  tenant setup in the Azure portal

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Find the QuoteLens project for INST347, locally or on my GitHub. It is a team project, and I
   am responsible for Azure Functions and the database. Review what the team has done and
   identify what remains for you and me."
2. "Check my Gmail for countertop quotes I received in the past, and see whether we can use them
   as sample data for this project."
3. "Add the PDFs and emails to QuoteLens as sample files, so we can confirm Document Intelligence
   can read them."
4. "Proceed carefully. My areas are the NoSQL database, Entra ID and Azure Functions. Do not
   change teammates' work; work only on our part. Review the GitHub Project board and update it
   so each teammate knows their tasks and we can track progress."
5. "Open the Azure portal and set up Entra External ID with me. Also proceed with saving the
   original PDFs to Blob Storage."

### Checks and responsibility

21 automated tests pass locally. Teammates' branches and Azure resources were read but not
changed. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: frontend deploy workflow (Nov 13)

- **Tool:** Claude Code, using the Claude Opus 5.5 model (Anthropic)
- **Date:** November 13, 2026
- **Used for:** the GitHub Actions workflow that deploys the frontend to the `quotelensapp` Web App

### What Claude Code produced

- Diagnosed the first deploy run's failure (the Deployment Center template runs npm, and the
  frontend has no `package.json`)
- Rewrote `.github/workflows/main_quotelensapp.yml` to deploy only the website files as a
  static site, run only when those files change, and check the site responds after deploying
- Reviewed the resources teammates added to `quotelens-rg` on November 13 (read only)

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "[Photo of the quotelens-rg resource list in the Azure portal]"
2. "[The workflow file Azure generated] Create a workflow that deploys from main. We also need to
   start merging the pull requests."

### Checks and responsibility

The workflow was checked against the Web App's settings (Linux, Node 22) and the first run's
log. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: broken workflows and the web app from the prototype (Nov 14)

- **Tool:** Claude Code, using the Claude Opus 5.5 model (Anthropic)
- **Date:** November 14, 2026 (PR #54 merged November 20)
- **Used for:** PR #53 (remove two failing workflows) and PR #54 (the React web app in `frontend/`)

### What Claude Code produced

- Found why every push to `main` failed: an unedited Node Function App template and an empty
  `main_quotelens-api.yml`. PR #53 removed both
- All of PR #54: the 11 prototype screens built in React with Vite, the demo mode that runs the
  API's rules in the browser, the live API client, 9 tests and `frontend/README.md`
- The message to the team about both pull requests

### Prompts

Edited for clarity and grammar; the meaning is unchanged. The prototype link is left out, as
are side requests about this file.

1. "Look at the actual program and tell me its status. The 'Deploy Node.js project to Azure
   Function App' workflow is still failing."
2. "Proceed with the fixes, and build the frontend from our prototype: [prototype link]. I am
   not sure whether Crislen has done it yet."
3. "Write a short message for the team chat about the two pull requests, with the people
   responsible and each pull request number."

### Checks and responsibility

The web app's 9 tests and its production build passed on November 14 and again on November 20,
before the merge. After the merge, the deploy succeeded and the live site served the new build.
Crislen was asked to review PR #54. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: branch and Azure cleanup, AI handoff docs (Nov 20)

- **Tool:** Claude Code, using the Claude Opus 5.5 model (Anthropic)
- **Date:** November 20, 2026
- **Used for:** repository and Azure housekeeping, and the AI handoff documents

### What Claude Code produced

- A status review of every branch and pull request. It deleted the six merged branches and
  `ksunwar-patch-1` at Hugo's request
- A comparison of PR #52 and PR #54, a local test and build of PR #54 before Hugo merged it,
  and the comment explaining why PR #52 was closed
- A review of `quotelens-rg` that found which resources were unused. At Hugo's request it
  deleted the empty `QuoteLensModel` app, its plan and storage, the empty
  `quotelens-cosmodbnosql` account, the old `quotelensrga225` storage, an unused deploy
  identity, and two stale web app settings
- `AGENTS.md`, `CLAUDE.md`, `docs/PROJECT_STATUS.md`, `docs/DECISIONS.md` and `docs/HANDOFF.md`
- Diagnosed why the AI studio still asked for Storage Blob Data Contributor (the role had not
  been saved, and it belongs to the AI resource's identity, not a person). Wrote the commands
  Hugo ran to create the `quotelensstudio` storage account and grant the two roles, then added
  them to the handoff documents
- Restored Adela's synthetic sample estimate from the deleted `Data/AI` branch with an answer-key
  README (PR #56), replayed Kristi's deletion of the root `local.settings.example.json` on a new
  branch, closed seven issues that were done or replaced (#8, #9, #12, #18, #22, #23, #47), and
  wrote the November 14 entry above from that session's log

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "What is the status of the QuoteLens branches on GitHub? What is still needed, what is
   closed, and what should I delete?"
2. "Delete ksunwar-patch-1."
3. "Compare web/app-from-prototype and frontend." followed by "Proceed."
4. "Review our Azure resource group and identify what can be deleted and what is still needed."
5. "Create an AI handoff system in this repository so teammates can use their own AI coding
   assistants to understand the project: AGENTS.md, CLAUDE.md, docs/PROJECT_STATUS.md,
   docs/DECISIONS.md and docs/HANDOFF.md. Use the codebase as the source of truth, separate
   verified facts from assumptions, do not change application code, and do not commit."
6. "The selected resource quotelens-rg-resource-4538 requires the Storage Blob Data Contributor
   role on this storage account to continue. I added the role manually, but the error remains."
7. "This is a real feature of the application. How can we achieve the same result with the
   student account? Billing to the student account is fine." followed by "Update the handoff
   documents."
8. "Assess whether we can delete the frontend and Data/AI branches or whether we still need them."
9. "Add the missing AI disclosure entry for PR #54. Redo Kristi's deletion of the root
   local.settings.example.json on a new branch from main, and close the issues too."

### Checks and responsibility

Every statement in the handoff documents was checked against the code, Git history, GitHub
issues and the Azure resource group on November 20. API tests (21) and web app tests (9) passed,
and the site and API responded after the cleanup. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 2, 2026 (real PDF extraction)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- `api/quotelens/ai_extraction.py` (reads a PDF with the gpt-5.4-mini deployment), the changes to
  `extraction.py` and `service.py`, `api/tests/test_extraction.py`, test isolation in `conftest.py`,
  `api/scripts/score_extraction.py`, `samples/expected.json` and the settings example
- Granted Hugo's account the Cognitive Services OpenAI User role on `quotelens-rg-resource-4538`,
  after Hugo approved it
- Ran the tests, the accuracy scorer and a local upload through the web app. Nothing was deployed

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Are you able to fix things so the application works? Look at the branches and tell me what we have."
2. "Proceed and take over."
3. "Can you test it live?"
4. "Please commit this and open a pull request."

### Checks and responsibility

API tests (25) passed. The scorer checks contractor, total and square footage; service statuses were
spot-checked on the repository samples only. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (finishing the extraction pull request)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- A review of the branches, and a notice in the web app for PDFs that could not be read
  (`FailedExtractionNotice`), with "Looks right" hidden until a name and total exist
- Documentation updates for real extraction
- Read-only checks of the Azure settings and role assignments

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Check the current branch against the others and tell me what needs to be fixed."
2. "Can we fix PR #58 so everything works once it is merged?"

### Checks and responsibility

API tests (25), web app tests (9) and the web app build passed. Hugo is responsible for this work
as submitted.

## Hugo Maciel Fraga: December 4, 2026 (merging, deploying and PR #59 fixes)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Merged PR #58, set the two extraction settings and deployed the API
- Reviewed PR #59 and fixed two problems on its branch: separately billed services were recorded
  as excluded, and failed Content Understanding reads were not marked as failed
- Checked the demo in a browser, locally and on the live site

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Merge and deploy."
2. "Use the function Adela created, apply it to the application and make sure the demo works."
3. "Check PR #59."
4. "Proceed with fixing the final pull request so the application is live. Identify what is missing.
   We will demo it to a classmate, so it must work."

### Checks and responsibility

API and web app tests and the web build were run. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (testing the merged application)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Ran the API and web app tests, scored model extraction on the 5 repository samples and 13 private
  quotes, and walked through upload to comparison locally and on the live site
- Results: repository samples 5/5 for contractor, total and square footage; private quotes 11/13
  totals and 12/13 areas
- Added this entry and the matching status note

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Test the application with the files we have and make sure things work."
2. "Push and merge what is needed. Kristi is working on the authorization part for sign-in."

### Checks and responsibility

Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (temporary demo passcode)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- A temporary shared passcode for the API (`DEMO_PASSCODE` setting), the passcode form on the sign-in
  page, tests, and the website build pointed at the deployed API

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "We will use the real application for the demo, not a local one."
2. "Let's use a temporary passcode."

### Checks and responsibility

API and web app tests and the web build were run. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (Google sign-in with Firebase)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Firebase ID token verification in the API with tests, email and password sign-in in the web app,
  and the build variables in the deploy workflow
- Installed the Firebase agent skills plugin (`firebase@firebase`)

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "We need sign-in authentication in our app. Use Firebase or another free service and make it work."
2. "Use Firebase Authentication with email and password, using the existing project
   quotelens-6c2d3, and register an app in it."

### Checks and responsibility

API and web app tests and the web build were run. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (removing the demo account and passcode)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Removed the temporary passcode (API, web app, tests) and the "Continue as Demo User" option, and
  updated the sign-in wording and docs

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Remove the class demo passcode box and the 'Continue as Demo User' option."

### Checks and responsibility

API and web app tests and the web build were run. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (sign-in fix)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Restored the sign-in function that the AI's earlier removal change had also deleted, and added a
  test for it

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Creating an account fails with 'n is not a function'." (with a screenshot)

### Checks and responsibility

The new test failed before the fix and passed after it; web tests and the build were run. Hugo is
responsible for this work as submitted.

## Hugo Maciel Fraga: December 4, 2026 (redacted sample quotes)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Redacted copies of countertop quotes (with PyMuPDF), grouped by job in `samples/redacted/`, and
  their README

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Add the other quotes to GitHub, in subfolders by type of quote."
2. "Proceed with redacted copies, then add them."

### Checks and responsibility

The AI checked page images and scanned the text for names and contact details. Hugo approved the
files for publication and is responsible for this work as submitted.

## Hugo Maciel Fraga: December 9, 2026 (repository cleanup)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- Removed the legacy INST347 Team Counter lab files (`addOne.js`, `getCount.js`, `db.js`,
  `version.js`, `server.js`, `package.json`, `package-lock.json`, `host.json`) and the unused
  root `index.html`, `styles.css` and `style.css` prototype files
- Moved `main.bicep` to `infra/main.bicep`
- Rewrote the root README to match the current app, and updated AGENTS.md and the docs to match

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Can you refactor the QuoteLens repository, removing what is not needed and making sure
   everything is well placed?"

### Checks and responsibility

API tests (55) and web app tests (10) and the web build were run. The deploy workflow was not
changed. Hugo is responsible for this work as submitted.

## Hugo Maciel Fraga: December 9, 2026 (pull request checks)

Tool: Claude Code (Claude Sonnet 5.5, Anthropic).

### What the AI produced

- `.github/workflows/checks.yml`, which runs the API tests, the web app tests and the build on
  every pull request to `main`, and the matching updates to the README, AGENTS.md and project status
- Deleted four failed November deployments and the unused `dev` environment from the GitHub
  repository, left over from a workflow removed on Nov 14

### Prompts

Edited for clarity and grammar; the meaning is unchanged.

1. "Why is this shown as not working?" (the Deployments panel on GitHub), then "Sure" to deleting them
2. "Do we have CI/CD for this?"
3. "Please add that" (the pull request checks)

### Checks and responsibility

The new workflow ran on its own pull request. The deploy workflow was not changed. Hugo is
responsible for this work as submitted.

## Other team members

Add your own entries here, with the tool and prompts.

## Adela Wallis: countertop estimate ingestion (Nov 20)

- **Tool:** OpenAI Codex (GPT-6)
- **Date:** November 20, 2026
- **Used for:** Python ingestion, Azure REST research, tests, and team setup documentation

### What Codex produced

A Content Understanding PDF client, a local CLI, draft normalization and validation, a backend
adapter, a synthetic response fixture, pytest coverage, and an ingestion guide.

### Prompt

Summary of the supplied “QuoteLens — Complete Data/AI Ingestion Pipeline” brief: inspect the
team repository and Azure setup, identify the analyzer service, implement secure CLI/Python
PDF analysis and raw output, normalize countertop estimates and flag uncertain values, preserve
the existing user confirmation flow, and document and test the work without paid calls or
Azure changes before approval.

### Checks and responsibility

The existing and new API tests and the offline CLI demo were run locally. After Adela
approved the live run and supplied the Azure configuration file, one live analysis of the
Architecture Stones sample succeeded. Codex checked the saved response, added coverage for
the analyzer's nested prices, and reran normalization locally against the saved response.
Adela can review the changes and the analyzer contract before submitting the work.

### App integration follow-up

**Prompt:** “complete the app integration”

Codex wired the Functions upload route to the Content Understanding client, added review
feedback and manual entry on analyzer failure, and tested the route through confirmation
and comparison using mocked Azure analysis. The React tests and production build were
run locally. The app integration was not deployed to Azure.

### Document Intelligence follow-up

Adela asked to use both Content Understanding and Document Intelligence. Codex added the
optional invoice fallback, displayed extraction disagreements in review, and tested the
fallback with mocked Azure responses.

Adela then authorized live verification. Codex ran one successful Document Intelligence
analysis of the Architecture Stones sample and combined it with the previously saved
Content Understanding response. The hosted upload route was not deployed or tested.
