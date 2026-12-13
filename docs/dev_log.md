# Development Log

Rules:
- Each entry answers the five questions below and is signed by its author.
- Write entries as things happen, not at the end.
- Each member only edits their own section.
- Minimum 8 entries in total. Every member writes entries.

Entry template:

**1. What did we build or decide?**
**2. What problem or error did we hit?**
**3. How did we find and fix it?**
**4. What was the security decision, and why?**
**5. What did we learn, and what is next?**

---

## Joseph Ryan Peñaflor

(Add your entries below. Start each with: `### Entry 1 — <date>`)

---

## Carla Eloisa Relorcasa

(Add your entries below. Start each with: `### Entry 1 — <date>`)
### 1. What sis we build or decide?
I built the LineLift front end in Flet (Python). Below are the following parts:
  - App shell (main.py): this part shows the gradient frame, the header and the footer. The page history for the back button, the splash-then-sign-in flow and a loop that reloads live data every few seconds can be seen on this part.
  - shared pieces (theme.py)
  - screens:
        home.py - the dashboard with the team section
        splash.py - the loading animation
        auth.py - sign in and register part together with the lockout countdown.
        student.py - it handles getting a number, booking appointments as well as                      the checking in part
        staff.py - it handles the "calling the next number" part, a sign where                       "done" or "no-show", walk-ins and the waiting list show.
        admin.py - it handles the system's capacity settings, its report,                            closures, accounts as well as the permission matrix.
    The other files that I contribute were requirements.txt, .gitignore, READ.md and assets/. I did the logos (LineLift), team photos (Carla, Dean and Joseph), as well as the backdrop/background.

Our team concluded:
1. Move all server calls into **api.py** from having each screen call the server. Then, a route change is patched at a single location.
2. Poll for live elements, rather than reloading the page. Then, the action of a teammate appears on each screen.
3. Set configuration variables from the environment variables (in **config.py**, not in the code). The same code is used for the desktop version or the version in the browser.
    

---

## Dean Victor Flores
(Add your entries below. Start each with: `### Entry 1 — <date>`)

### Entry 1 - 11 Dec 2026
**1. What did we build or decide?**
Today, I ______ (What you did). The files or folders I touched were ______. We decided to ______ instead of ______ because ______.

**2. What problem or error did we hit?**
When I ran ______, I expected ______ but got ______.
The error message said: "______".

**3. How did we find and fix it?**
I first tried ______. It did not work because ______.
What finally fixed it was ______, which I found by ______.

**4. What was the security decision, and why?**
I chose to ______ (one real decision) so that ______ cannot happen.
The risk we had not done this was ______.

**5. What did we learn, and what is next?**
Something I did not know this morning: ______.
My next task is ______, and I will know it is done when ______.
