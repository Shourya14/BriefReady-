# BriefReady: Team Work Guide

**Team DEV-X · Starting from zero · 31 December 2026**

## How the work flows

1. **Setup:** everyone installs tools and creates accounts.
2. **Base:** build the empty project together (the skeleton that everything else is added to).
3. **Parallel work:** all four build their own parts at the same time.
4. **Joining:** connect the parts and test the whole app.

## 25% share each

| Member | Share | Role | Owns |
| --- | --- | --- | --- |
| Om | 25% | Backend Lead | Core backend design & API logic; AI extraction in fixed format; quote check |
| Shourya | 25% | Frontend and Backend Features | 50% of screens (split-view workspace); Profile Linking; Cross-Chat Memory |
| Shravani | 25% | API and Frontend Engineer | 50% of screens (forms & views); connecting screens to backend; error messages & phone-friendly design |
| Shridhar | 25% | Database, DevOps | Database design & saving; deployment & updates; API testing; change tracker & PDF handling |

## Folder Ownership (Parallel Work)

| Member | Owns |
| --- | --- |
| **Om** | `backend/ai/`, `backend/briefs/` |
| **Shourya** | `frontend/workspace/`, `frontend/profile/`, `backend/profiles/` |
| **Shravani** | `frontend/chat/`, `frontend/screens/` |
| **Shridhar** | `frontend/app/`, `frontend/components/`, `frontend/lib/`, `backend/config/`, `backend/core/`, `backend/projects/`, `backend/changes/`, `backend/files/` |

### Om: AI and brief
1. Analyse a request and label each point Confirmed, Unclear or Missing.
2. Check that each quote really exists in the client's message.
3. Calculate the completeness score.
4. Make ranked questions, then the brief with "done means" tests.
5. Add project-type checklists and conflict warnings.
6. Add fit calculation, promise checker and client update drafts.

### Shourya: workspace, profile and memory
1. Show the original request beside the labelled points.
2. Build the profile form and save it.
3. Show the fit report screen.
4. Suggest the right project for a new chat.
5. Let users paste profile text for the AI to fill in the form (Om helps).

### Shravani: chat and feature screens
1. Chat box, project type and action menu.
2. Questions and Brief screens.
3. Changes and Status screens.
4. Workflow diagram.
5. Voice input.

### Shridhar: saving, changes, files and going online
1. Save projects, chats and messages.
2. Make sure users can open only their own data.
3. Save brief versions and track changes and task status.
4. Read uploaded PDFs and download questions as PDF.
5. Test and keep the online app working.

**Important:** Supabase row-level security may not protect requests made through your Django backend. So Django itself must check the owner every time.

## Daily routine

1. Get the latest shared code.
2. Create a branch for one small feature.
3. Start your prompt with: *"Read PRODUCT.md and API.md. Edit only my folders. Show your plan before changing anything."*
4. Run and test the feature yourself.
5. Open a pull request and let one teammate check it.
6. Merge, then test the online link.

## Rules

- Never upload secret keys to GitHub or put them in frontend code.
- Only Shridhar changes database tables (`backend/core/`).
- Tell the team before changing `API.md`.
- Ask before editing someone else's folder.
- If something breaks, give the AI the full error message and ask it to explain the cause first.
