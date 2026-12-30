# BriefReady: How the Product Works

**Team DEV-X · MeetAndHack · Working product design, 31 December 2026**

## The product in one line

BriefReady is a chat-style web app where a freelancer or small team drops in a vague client request and gets back a checked brief, the questions to ask, a fit report and a record of every later change. It works like Claude: a sidebar, a chat in the middle, and each project keeps its own chats.

**One rule runs through everything: nothing is marked Confirmed without the client's own words behind it.**

## Screen layout

| Area | What it holds |
| --- | --- |
| Left sidebar | New chat, New project, project list with chats inside, search, profile |
| Centre | Chat with the AI, plus the message box at the bottom |
| Right panel | Tabs for the current project: Request, Points, Questions, Fit, Brief, Changes, Status |
| Top bar | Project name, project type, completeness score, export |

On a phone, the sidebar becomes a menu and the right panel opens as a full screen.

## The message box

- **Attach:** PDF or text file.
- **Microphone:** speech to text, which the user can correct before sending.
- **Project type:** Software, Hardware / Electronics, Mechanical, Graphic design, Marketing, Content, Other.
- **Action menu:** the user picks what they want back.

| Action | What the user gets | Opens tab |
| --- | --- | --- |
| Analyse request (default) | Points marked Confirmed, Unclear or Missing | Points |
| Ask the client | Ranked, editable questions | Questions |
| Project fit report | Skill, budget and deadline check | Fit |
| Create brief | Editable brief and checklist | Brief |
| Check for changes | New message compared with the agreed brief | Changes |
| Workflow diagram | Step-by-step plan of the agreed work | Brief |
| Status update | Done, pending and a draft message to the client | Status |

Typing normally also works. If someone writes "will this fit my schedule?", the app runs the fit report.

## Sign-up and profile

The user signs in with Google, then fills a profile once. It can be edited at any time.

| Field | Used for |
| --- | --- |
| Services and skills | Job matching |
| Rates (hourly or per deliverable) and minimum project price | Underpricing alert |
| Weekly available hours and booked dates | Deadline check |
| Past work and tools | Fit report |
| Upwork or Fiverr link (optional) | Shown as a reference |

Three ways to fill it:
1. Type the details into a form.
2. Paste profile text or upload a profile PDF. The AI fills the form and the user approves it before saving.
3. Add an Upwork or Fiverr link. Do not promise automatic reading from a link: these sites limit scraping and API access, so check their current terms first. Options 1 and 2 are the dependable ones.

## Projects, chats and memory

A project is one client job. It holds its chats, original messages, files, points, brief versions and change history.

- **New project:** enter a name, client and type.
- **New chat inside a project:** it already knows that project's details.
- **New chat from the home screen:** after the first message, the app suggests a project: "This looks like Cake Shop Logo. Add it there?" The user confirms, picks another, or starts a new one.

The app never moves a chat silently, because a wrong guess would mix two clients' details. One project's content is never used in another. Only the user's own profile is shared across projects.

## Features, step by step

### 1. Input and import
- Paste a message, upload a PDF, speak, or type.
- Browser extension: the user highlights chat or email text, clicks "Send to BriefReady" and chooses a project. It takes only the selected text.
- The original stays in the Request tab, unchanged. Every later message is added with its source and date.
- Scanned PDFs have no readable text. The app says so and asks for pasted text.

### 2. Smart AI analysis
The AI pulls out deliverables, features, constraints, dates, budget and who provides what. It follows C.L.E.A.R.: Context, Length, Examples, Audience, Role.

| Label | Meaning | Example from "Design a simple, modern logo for my cake shop soon" |
| --- | --- | --- |
| Confirmed | Clearly stated, with a quote | Deliverable: logo ("logo for my cake shop") |
| Unclear | Mentioned but vague, with a quote | Deadline: "soon"; style: "simple, modern" |
| Missing | Not mentioned | File formats, colours, budget |

Clicking a point highlights its quote in the original. The user can edit or relabel any point; edited points show "Added by you".

### 3. Gap detection and clarification
- A checklist per project type finds what is missing. A logo needs formats, colours, usage and revision count. A website needs pages, content owner, hosting and integrations.
- Vague words such as "soon", "modern" or "cheap" are flagged.
- Clashes are flagged, for example "ready in 3 days" against "include a full online store".
- Questions are ranked: first those that change price or deadline, then scope, then style.
- The user edits and copies them, or downloads a PDF. The app does not message the client by itself.
- Client answers are pasted back. Points and score then update.

### 4. Project fit report and decision support
Keep two scores separate:
- **Completeness score:** Confirmed required items divided by all required items (e.g. 7 of 10 = 70%).
- **Fit result:** whether this freelancer should take the job.

| Check | Compares | Result |
| --- | --- | --- |
| Skills | Needed skills and profile | Match, partial, or gap |
| Budget | Client budget and the user's rates times estimated hours | OK, or underpriced by an amount |
| Deadline | Due date and available hours | Achievable, tight, or not achievable |

The report ends with risks and a suggestion: **Accept**, **Ask first**, or **Consider declining**. Estimated hours are editable. If budget or deadline is missing, the result reads "Cannot assess yet" and links to the question to ask.

### 5. Brief creation and planning
- The brief has: goal, deliverables, features, out of scope, materials and who provides them, deadline, price, revisions, "done means" tests and open points.
- Only confirmed details and the user's own entries go in. Everything else reads **To be confirmed**.
- Each task gets a finish test, such as "Logo delivered as SVG and PNG, approved by client". Suggested tests stay marked as proposals until agreed.
- A checklist and workflow diagram are made from the brief.
- Promise checker: paste your draft reply and it flags commitments the brief does not support.
- The user marks the brief as **Agreed** after the client accepts it. That version is locked.

### 6. Change tracker and project management
When a new client message arrives, the app compares it with the agreed brief and lists what was added, changed, removed or in conflict, each with a quote. The user estimates or edits the extra time and charge, then drafts a change request. An approved change creates a new brief version.

The Status tab shows each item as **Not started**, **In progress**, **Waiting for client** or **Done**. It also drafts client updates.

## A complete example

1. Priya, a designer, has her rates and skills saved.
2. She pastes: "Design a simple, modern logo for my cake shop soon."
3. The app suggests a new project, **Cake Shop Logo**, and she confirms.
4. Analysis shows the logo as Confirmed, "soon" and "modern" as Unclear, and formats and budget as Missing.
5. She sends the questions. The client replies: "Need it by 20 January, PNG is fine, budget ₹3,000."
6. The fit report compares ₹3,000 with her rate and warns if it is too low.
7. She creates the brief, gets the client's approval and marks it Agreed.
8. Later the client writes: "Can you also do a menu card?" The Changes tab shows an addition, and she sends a new price before starting.

## How it works behind the screen

1. The Next.js frontend sends the message or file to the Django REST backend.
2. The backend extracts text and sends it, with the type's checklist, to Gemini.
3. Gemini returns structured JSON, which Pydantic validates.
4. The quote gate checks that each quote exists in the source. A point that fails is downgraded to Unclear and flagged.
5. Code, not the AI, works out the completeness score and price arithmetic.
6. Results are saved in Supabase and shown in the right panel.

The quote gate proves a quote exists, not that it supports the point. The user's review is still needed.

Gemini 1.5 Flash is retired. Use a current Gemini Flash model and keep its name in a setting (`GEMINI_MODEL`).

## Data tables

| Table | Main contents |
| --- | --- |
| `users`, `profiles` | Login, skills, rates, availability |
| `projects` | Owner, client, type, status |
| `chats`, `messages` | Conversation in each project |
| `sources` | Original request text and files |
| `points` | Label, quote, category, edited by |
| `questions` | Text, priority, answer |
| `briefs` | Version, content, agreed date |
| `changes` | Difference, time, charge, approval |

## Privacy and safety

- Each user can see only their own data, enforced by Django ownership checks on every request and Supabase row-level security.
- Gemini keys stay on the backend.
- Users can delete a project, its files and its profile data.
- Client messages are treated as content to analyse, never as instructions to the AI.
- Users are told that text goes to an AI service, and to remove passwords and ID numbers first.
