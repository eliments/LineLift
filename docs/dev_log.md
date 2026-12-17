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

### Entry 1 — 19 November 2026

**1. What did we build or decide?**

I set up the frontend project and worked on `README.md`, `.gitignore`, `config.py`, and `requirements.txt`. We decided to use environment variables for application settings so the same application could run in desktop and browser environments.

**2. What problem or error did we hit?**

While installing the packages using `pip install -r requirements.txt`, I encountered a package installation error. Unfortunately, I did not preserve the exact error message.

**3. How did we find and fix it?**

I checked the Python environment and discovered that the project needed a newer Python version. I used a virtual environment with Python 3.11 and reinstalled the required packages.

**4. What was the security decision, and why?**

I configured `.gitignore` to exclude local files and sensitive or unnecessary directories, including `.venv/`, `__pycache__/`, and `storage/`. This helps prevent accidentally committing local environment files and data.

**5. What did we learn, and what is next?**

I learned the importance of checking Python versions and managing project dependencies through a virtual environment. My next task was to develop `api.py` to communicate with the backend.

**Author:** Carla Eloisa Relorcasa

### Entry 2 — 20 November 2026

**1. What did we build or decide?**

I developed `api.py`, which handles communication between the frontend and backend. We decided to centralize API requests in one file so that changes to server routes could be managed in one place.

**2. What problem or error did we hit?**

When I ran the application without starting the backend, the frontend did not handle the connection failure properly and became unresponsive.

**3. How did we find and fix it?**

I tested the application with the backend disabled and reviewed how connection errors were handled. I improved the error handling by catching HTTP-related exceptions and displaying a readable `ApiError` message when the server could not be reached.

**4. What was the security decision, and why?**

I decided not to save login tokens in ordinary files. This reduces the risk of exposing authentication tokens on shared computers or through accidentally shared files.

**5. What did we learn, and what is next?**

I learned that frontend applications should handle backend connection failures gracefully. My next task was to develop the application shell, theme, and home screen.

**Author:** Carla Eloisa Relorcasa

### Entry 3 — 23 November 2026

**1. What did we build or decide?**

I developed the initial application interface using `theme.py`, `main.py`, `screens/home.py`, and `screens/splash.py`. I also organized the required assets. We decided to centralize colors and reusable interface components in the theme file to maintain a consistent appearance.

**2. What problem or error did we hit?**

While running `main.py`, I encountered compatibility issues involving the Flet version and the application's interface components. The exact error message was not recorded.

**3. How did we find and fix it?**

I reviewed the Flet documentation and adjusted the application code to follow the API used by the installed Flet version. I also configured the assets directory through `ft.run()` so the application could access its images.

**4. What was the security decision, and why?**

I restricted the application's image resources to the designated `assets/` directory. This helps prevent unintended access to unrelated local files when the application runs in web mode.

**5. What did we learn, and what is next?**

I learned that framework updates can introduce changes that require adjustments to existing code. My next task was to implement the sign-in and registration screens.

**Author:** Carla Eloisa Relorcasa

### Entry 4 — 27 November 2026

**1. What did we build or decide?**

I developed the sign-in and registration screens. We decided that registering a new account should be separate from signing in, rather than automatically logging users in after registration.

**2. What problem or error did we hit?**

During testing, I encountered an issue with the login lockout behavior. After repeated unsuccessful login attempts, the application displayed a "Too many attempts" message, but the countdown and button state did not always behave correctly when navigating between screens.

**3. How did we find and fix it?**

I tested the login lockout behavior and adjusted the countdown handling. I used the server-provided `retry_after` value to determine how long the user should wait. I also improved the handling of screen updates during the countdown.

**4. What was the security decision, and why?**

I initially planned to display demo credentials only when `LINELIFT_SHOW_DEMO=1` was enabled. This prevents demo credentials from being unnecessarily exposed in a deployed application. The backend remains responsible for enforcing login restrictions, while the frontend displays the countdown.

**5. What did we learn, and what is next?**

I learned that security restrictions must be enforced by the backend and properly communicated by the frontend. My next task was to implement live updates for the queue board.

**Author:** Carla Eloisa Relorcasa

### Entry 5 — 1 December 2026

**1. What did we build or decide?**

I developed `widgets.py`, which contains the live board, closed-day banner, and calendar components. I also implemented the polling mechanism in `main.py`. We chose a two-second polling interval so that users could see queue updates without manually refreshing the application.

**2. What problem or error did we hit?**

During testing, the board refreshed unexpectedly and caused problems with the current interface state. In some cases, text being entered was lost. The exact error message was not recorded.

**3. How did we find and fix it?**

I observed the application's behavior while entering information and testing the polling mechanism. I adjusted the update process to check whether controls were still mounted and used a live-update mechanism to avoid unnecessary redraws when the data had not changed.

**4. What was the security decision, and why?**

I decided that the frontend should log out the user when the server returns an HTTP 401 response. This prevents an expired session from continuing to appear valid in the interface.

**5. What did we learn, and what is next?**

I learned that frequent interface updates must be handled carefully to avoid interrupting user input. My next task was to develop the student screen, including queue-number requests.

**Author:** Carla Eloisa Relorcasa

### Entry 6 — 5 December 2026

**1. What did we build or decide?**

I developed `screens/student.py`, which provides student functions such as getting a queue number, cancelling a request, booking an appointment, and checking in. We decided not to include the appointment form in automatic live updates so that users would not lose their current selections while filling it out.

**2. What problem or error did we hit?**

During testing, I encountered an event-handling compatibility issue involving a Flet dropdown component. The exact error message was not recorded.

**3. How did we find and fix it?**

I reviewed the dropdown event handling and consulted the Flet documentation. I adjusted the event callback to use the appropriate event property supported by the installed version.

**4. What was the security decision, and why?**

I kept frontend restrictions for unavailable services, closed days, and full offices, but relied on the backend to enforce the actual queue limits. This prevents users from bypassing restrictions by modifying the interface.

**5. What did we learn, and what is next?**

I learned that interface components may have different event-handling methods depending on the framework version. My next task was to develop the staff screen.

**Author:** Carla Eloisa Relorcasa

### Entry 7 — 9 December 2026

**1. What did we build or decide?**

I developed `screens/staff.py`, which provides staff functions such as calling the next number, marking transactions as done or no-show, registering walk-ins, and viewing the waiting list. We decided that staff members should only manage the office assigned to their accounts.

**2. What problem or error did we hit?**

During testing, I encountered an authorization restriction when attempting to access an office other than the one assigned to the staff account. The exact error message was not recorded.

**3. How did we find and fix it?**

I reviewed how the application obtained the signed-in staff member's office information. I used `app.me["office"]` so that the frontend would use the office associated with the current account instead of an arbitrary office identifier.

**4. What was the security decision, and why?**

I designed the staff interface to use the office assigned to the signed-in account. Backend role and permission checks remain responsible for enforcing access restrictions. This helps prevent unauthorized staff from managing another office's queue.

**5. What did we learn, and what is next?**

I learned that frontend interfaces should respect server-side authorization and display meaningful server responses. My next task was to develop the administrator screen.

**Author:** Carla Eloisa Relorcasa

### Entry 8 — 16 December 2026

**1. What did we build or decide?**

I developed `screens/admin.py`, which provides administrative functions such as capacity management, reports, office closures, account management, permission viewing, and clearing the day's queue. We decided to require confirmation before clearing the day's numbers because this action cannot easily be undone.

**2. What problem or error did we hit?**

While testing capacity management, I entered an empty value in a field. The application encountered a `ValueError` because the empty input could not be converted into an integer.

**3. How did we find and fix it?**

I tested the capacity form using empty fields and reviewed the input conversion process. I improved the error handling so that invalid numeric inputs would display a readable message instead of causing an application crash.

**4. What was the security decision, and why?**

I added a confirmation dialog before the administrator clears the day's queue. This reduces the risk of accidentally performing a destructive action. Administrator permissions are enforced by the backend.

**5. What did we learn, and what is next?**

I learned the importance of validating user input before processing it. My next task was to test the application with all three main user roles and prepare it for deployment with `LINELIFT_SHOW_DEMO=0`.

**Author:** Carla Eloisa Relorcasa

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
