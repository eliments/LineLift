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