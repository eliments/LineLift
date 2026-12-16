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

### Entry 1 - 13 December 2026

**1. What did we build or decide?**
I worked on the authentication and password security features of LineLift. I implemented password hashing using bcrypt, password validation, login authentication, and account lockout. The files I worked on included auth.py and related authentication tests.

**2. What problem or error did we hit?**
I encountered issues while checking password verification and authentication behavior. Some invalid password inputs needed to be handled safely.

**3. How did we find and fix it?**
I reviewed the password verification function and improved its input validation and error handling. I then ran the authentication and password security tests.

**4. What was the security decision, and why?**
I decided to use bcrypt instead of storing plain-text passwords because it protects users' passwords if the database is exposed.

**5. What did we learn, and what is next?**
I learned how password hashing, password policies, and account lockout help protect user accounts. My next task was to complete JWT session handling and RBAC.

**Author:** Joseph Ryan Peñaflor

### Entry 2 - 14 December 2026
**1. What did we build or decide?**
I worked on Role-Based Access Control (RBAC) for LineLift. I implemented role and permission checks for Student, Staff, Administrator, and Auditor accounts. I also worked on administrative safeguards and authorization tests.

**2. What problem or error did we hit?**
During testing, I found that the Staff demo account unexpectedly had Administrator permissions.

**3. How did we find and fix it?**
I inspected the account's assigned roles and discovered that it had both Staff and Administrator roles. I removed the unintended Administrator role and verified that Staff no longer had administrative permissions.

**4. What was the security decision, and why?**
I implemented safeguards against self-escalation, removal of the last active Administrator, and combining the Auditor role with other roles.

**5. What did we learn, and what is next?**
I learned that checking individual permissions is not enough if an account has unintended role assignments. My next task was to finish contact information encryption and verify the account management interface.

**Author:** Joseph Ryan Peñaflor

### Entry 3 - 15 December 2026
**1. What did we build or decide?**
I completed additional work on confidential contact information protection and the Accounts Management interface. I also updated security_design.md and created rbac_gate_check.md.

**2. What problem or error did we hit?**
I encountered an issue where the contact retrieval function received the actor ID and target user ID in the wrong order.

**3. How did we find and fix it?**
I reviewed the function calls in AccountsViewModel and corrected the argument order. I then tested contact access using the four demo roles.

**4. What was the security decision, and why?**
I used Fernet encryption for confidential contact information and permission checks before retrieving decrypted data. I also ensured that contact information is masked before display.

**5. What did we learn, and what is next?**
I learned how encryption, authorization, and masking work together to protect confidential information. The combined security test run completed with 136 passing tests and zero failures. My next task is to review the remaining security documentation and coordinate integration with the group.

**Author:** Joseph Ryan Peñaflor
---

## Carla Eloisa Relorcasa

(Add your entries below. Start each with: `### Entry 1 — <date>`)
### Entry 1 -
**1. What did we build or decide?**
  I set up the front end project. I modified the files that I touched: **README.md**, **.gitignore**, **config.py**, **requirements.txt**. We decided to use environment variables rather than modifying the code so that the same app can be run in a desktop application or browser.

**2. What problem or error did we hit?**
  I was trying to install the package using **pip install -r requirements.txt** as I wanted it to be installed in a clean state, but instead was asked for package version error. (I wasn't able to retrieve the exact message. It was probably: "No matching distribution found for flet>=1.0" due to an old version of Python. Flet 1.x requires Python 3.10+ only.

**3. How did we find and fix it?**
  I installed the packages again, but it didn't work as the Python version was too outdated. I discovered a new virtual environment (venv) created by what fixed, with Python 3.11, by running **python --version**.

**4. What was the security decision, and why?**
  I decided to use environment variables to store the server info and settings, and not include **.venv/, pycache/ and storage/** in **.gitignore**. This prevents accidentally committing local files and settings. The threat was about leaking local data from the repository.

**5. What did we learn, and what is next?**
  I learned that Flet 1.x needs Python 3.10+. My next step is to write the **api.py** and I will know that when it can call the backend, that's when it is done.

## Entry 2 -
**1. What did we build or decide?**
  I Wrote the one file **api.py**, which communicates with the backend. We chose to place all calls in one file rather than calling the server from each screen - a route change would then be corrected in one place.

**2. What problem or error did we hit?**
  While running the app without the backend, I was expecting a friendly message due to the app crashing. The following is not a verbatim copy of the message: It was probably httpx.ConnectError: connection refused.)

**3. How did we find and fix it?**
  I tried to turn a blind eye to it, but the app kept freezing on all screens. This was the one thing that httpx was stuck on.I found these by testing with the backend disabled: HTTPError, and raising my own ApiError("Can't reach the LineLift server…").

**4. What was the security decision, and why?**
  I decided not to store the login token to a file, so a captured file or shared computer will not allow a user to log in. Otherwise, a saved token might be stolen.

**5. What did we learn, and what is next?**
  Learned that errors need to be readable messages. My next task is the shell, theme and home screen and when the app is running I know it is complete.

## Entry 3 -
**1. What did we build or decide?**
  I set up the **theme.py, main.py, screens/home.py** and **screens/splash.py**, and **assets/**. We thought it would be more convenient if we placed colors and buttons into one theme file and it will look the same throughout.

**2. What problem or error did we hit?**
  I was running python **main.py** and expecting the dashboard and instead I get an error. Flet 1.x changed the names of certain elements (such as ft.Padding.only), and so it is likely that AttributeError: module 'flet' has no attribute 'padding' was raised. If the image of the logo has been deleted, it may appear as a broken picture as well.

**3. How did we find and fix it?**
  I had tried to use the old tutorial code, but it was not working due to the change in names in Flet 1.x. I noticed that the name 1.x existed in what fixed made and had to pass in **assets_dir** in **ft.run**, which I found in the Flet docs and by testing.

**4. What was the security decision, and why?**
  The app can't show other files on the computer because I went so far as to only serve images from the **assets/** folder. The danger was that private documents would be exposed when in web mode.

**5. What did we learn, and what is next?**
  Changed many names in Flet 1.x. My next step is sign in and register; I will know when it is done when I can log in.

## Entry 4 -
**1. What did we build or decide?**
  I have created screens to sign in, and register/decided. We don't want to automatically log users in, so we chose to register and then have the user log in.

**2. What problem or error did we hit?**
  I had tried 5 bad passwords and I thought a lockout should have been occurring, but instead I got a button that was stuck. The error message says "Too many attempts" (HTTP 429) error, or a RuntimeError when the countdown updated a screen that was already off the screen.

**3. How did we find and fix it?**
  I updated the button directly at first but it doesn't work when I switch to another screen. What solved it was to put the countdown loop in a try/except statement and use the server's retry_after value which I determined through experimentation with the lockout.

**4. What was the security decision, and why?**
  Initially I wanted to hide the password field but also make it available if LINELIFT_SHOW_DEMO=1. This prevents the individuals from reading the demo passwords on a real site. The lockout is my teammate's back-end and I just display the countdown.

**5. What did we learn, and what is next?**
  The front end should show the limits and the backend should enforce the limits. Next is live updating, when you know, the board will refresh itself.

## Entry 5 -
**1. What did we build or decide?**
  Created **widgets.py** (live board, closed day banner, calendar) and the polling loop in **main.py**. We have chosen to poll at various intervals of time set at 2 seconds - this will ensure that everyone will see the changes made quickly.

**2. What problem or error did we hit?**
  Sadly, the board refreshed and I had thought it would be a quiet update but I got the crash and the typed text was gone. The error message could not be retrieved: Most likely RuntimeError: An unmounted control was used in the call to page.

**3. How did we find and fix it?**
  I've tried calling **update()** on each poll, but that interfered with typing and caused unmounted controls. It was a **mounted()** check and a Live class that redraws only when there is truly a change in data, I noticed this by watching the screen as I typed.

**4. What was the security decision, and why?**
  I decided to log the user out if the server responds with 401, meaning that an expired one won't continue to operate. The concern was that someone could remain "logged in" to a "dead session".

**5. What did we learn, and what is next?**
  I learned to pay attention to data changes and redraw. My next task is the student screen, I will know it is done when a student can get a number.

## Entry 6 -
**1. What did we build or decide?**
  I built **screens/student.py** (get a number, cancel, book and check in). The booking form was not included in the live refresh as this could mean that a student's preference would be lost.

**2. What problem or error did we hit?**
  I put the student screen on my run and saw an error that I didn't see when running on my own computer. Not able to retrieve the exact message. It is very likely that it was a type error: unexpected keyword argument 'on_change', because Flet 1.x dropdowns are at least dependent on on_select).

**3. How did we find and fix it?**
  I tried on_change, but it didn't work. This was fixed by what is named on_select, which I stumbled upon by reading the error and the Flet docs.

**4. What was the security decision, and why?**
  I decided to keep the buttons disabled for display (closed day, full office) and have the server determine whether they are really disabled. If someone would be editing the UI then they would not be able to pass the daily limit. Otherwise, this limit might be bypassed.

**5. What did we learn, and what is next?**
  I learned that there are different event names for Flet 1.x. On to the staff screen part,  when they dial the next number, I'll know it's complete.

## Entry 7 -
**1. What did we build or decide?**
  I built **screens/staff.py** (call next, done, no-show, walk-in, waiting list). We decided that staff can only access their own office, that's from the signed in account.

**2. What problem or error did we hit?**
  I thought that if I tried an action on the incorrect office, it would work, but it did not. I wasn't able to retrieve the error message, i think it was probably a "Forbidden" (HTTP 403) error.

**3. How did we find and fix it?**
  At first, I tried using a different office ID, but failed for the reason that staff can only manage their own. I fixed it using the **app.me["office"]** and shows the server's message.

**4. What was the security decision, and why?**
  I opted to only share the staff member's office, with the role based access part of the backend to handle that. This prevents one office dominating another. The threat was to unauthorized uses.

**5. What did we learn, and what is next?**
  The UI should not guess at server errors, but show them instead. Next will be the admin screen which I'll know I did when capacity changes save.

## Entry 8 -
**1. What did we build or decide?**
  I built the screens/admin.py (capacity, report, closures, sccounts, permission matrix, clear today) and finish the final test. Our team decided to ask for confirmation before the system clear today's numbers.

**2. What problem or error did we hit?**
  I tried to save capacity with an empty box but it only gives an error. The error shows ValueError: invalid literal for int() with base 10: ' '

**3. How did we find and fix it?**
  I used to convert box text directly which crashed on empty input – this was fixed. I found out that it was catching ValueError and displaying the text "Type only whole numbers" by entering the empty fields.

**4. What was the security decision, and why?**
  I opted to use a confirm dialogue for “Clear today's numbers” as this action can not be undone. The dangerous part was that one click could delete all the numbers. Admin only rule itself is implemented in the backend.

**5. What did we learn, and what is next?**
  Validate input before sending it. Next is that I need to test all three roles with the back and then deploy with **LINELIFT_SHOW_DEMO=0**. I'll know the job is complete when there's no crashing of any role.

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
