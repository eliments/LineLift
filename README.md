# LineLift

LineLift is a web-based queue and appointment management system for the administrative offices of Camarines Sur Polytechnic Colleges (CSPC): the Registrar, Cashier and ID Validation. Students receive a queue number on their phone or computer, view the queue in real time, and only proceed to the queue number.


## Parts
* `frontend/` - the app, built with **Flet** (Python). Dashboard, sign-in, student, staff and admin screens. See `frontend/README.md`
* `backend/` - **Flask** API: accounts, RBAC, queue rules, closed days, reports. Uses a SQLite database (`backend/linelift.db`, created on first start). See `backend/README.md`
* `index.html`, `css/`, `js/`, `assets/` - the first HTML/JavaScript prototype of the screens, kept for reference. It keeps its data in the browser and does not use the backend

When it is finally their turn, they come to the office. Staffs ring and serve from their own window, and administrators. Set daily limits, vacations, accounts and reports. CSPC was developed by the students of the 3rd year BS Computer Science of the College of Computer Studies (CCS).

\---

## The Problem

Students would line up as early as 5:00 AM at the guard station at the campus for a transaction. When they came to the line, many were still waiting for the line to be empty or that the daily limit had been reached. Waiting was unpredictable, and there was no way of knowing how long a transaction would take.



LineLift brings the queue through online, for students:

* No longer have to be there at dawn to line up;
* Immediately determine whether there are still numbers available that day;
* See how many people are ahead of them and an estimated waiting time;
* Receive notification if their turn is close.

\---

## Features

### Student

* Set up an account for a student (Student ID + password) and log in.
* Select an office and a service then obtain a queue number (e.g. REG-007).
* See the office's remaining numbers ("12 numbers left") and the average minutes per student.
* Each Track the number will show: status (Waiting / Being served), people ahead, estimated wait and the number currently being served.
* Receive an alert if three or less students are ahead and when it is their turn.
* Remove document(s) to be brought for the service selected (e.g. valid school ID and a clearance for Request TOR).
* Rescind the number that is called. Slot is released.
* View today's history (done, no-show, cancelled) and the live queue board.

### Office Staff (Registrar, Cashier, ID Validation)

* Each staff role will be linked to one office and only be able to use that one office.
* Call next student, mark current student Done or mark a No-show.
* Provide students who don't have a phone or internet with walk-up numbers.
* See the waiting list with each student's name, service and waiting time.

### Administrator

* Assign a daily limit (number of students per day) to each office and the minutes per student used to estimate wait-time.
* See daily report of each office: numbers issued, served, no-shows, cancelled, average waiting time, average service time and peak hour.
* Handle transaction calendars: add/remove holidays and closures.
* Add and delete staff and admin accounts.
* Look at the permission matrix to see what each role is able to do.
* Clear today's numbers.

### For everyone

* Live queue board for all offices, showing the number being served, how many numbers have been issued and a tag of "Full today" when limit exceeded.
* Transaction Calendar with Open and Closed Days.
* Responsive Design for mobile, tablet and desktop.

\---

## Offices and services

|Office|Services|Default daily limit|Minutes per student|
|-|-|-|-|
|Registrar (`REG`)|Request TOR, Good Moral Certificate, Certificate of Registration, Certificate of Enrollment|50|6|
|Cashier (`CSH`)|RLE, Pay Other Fees|50|4|
|ID Validation (`IDV`)|ID Validation|50|2|

The daily limit and minutes per student can be modified at any time by the admins.

\---

## How the queue works

1. A student logs in and clicks to select an office and a service, and then clicks Get number.
2. The system issues the next number for that office (`REG-001`, `REG-002`, ...). Numbers are repair per office \& repeat each day.
3. Any rules that are set when a number is called:
* No numbers are issued on Saturday, Sunday and Holidays;
* If the daily limit is reached at the office, no numbers will be issued;
* A student may have one number activated at a time.

4\. Estimate of waiting time: Students ahead x minutes per student for that office.

5\. Staff press Call next. The student is placed on the "Being served" status and the board is updated.

6\. Staff completes with Done or No-show. Cancelled numbers free up their slot.

7\. The queue board refreshes automatically (every 2.5 seconds or so).

\---

## Roles and permissions (RBAC)

Assigning the permissions of access is based on specific roles. Each action validates the permission before performing action. Actions also make sure that the staff member is a staff member of that office.

|Permission|Student|Staff|Admin|
|-|:-:|:-:|:-:|
|`queue.view` View the live queue board|Yes|Yes|Yes|
|`ticket.create` Get a queue number|Yes|-|-|
|`ticket.cancel.own` Cancel own number|Yes|-|-|
|`queue.call` Call next student (own office only)|-|Yes|-|
|`queue.complete` Mark done or no-show (own office only)|-|Yes|-|
|`walkin.issue` Issue walk-in number (own office only)|-|Yes|-|
|`capacity.set` Set students to accommodate|-|-|Yes|
|`reports.view` View reports|-|-|Yes|
|`accounts.manage` Manage staff and admin accounts|-|-|Yes|
|`data.reset` Clear today's numbers|-|-|Yes|
|`calendar.manage` Manage holidays and closures|-|-|Yes|

The app loads a new queue of a couple of sample Registrar entries each day.

\---
>>>>>>> 54a7643 (Update README with detailed project and system description)

## Run it

No installation is needed. Download or clone the project, then either:

**Option 1:** open `index.html` in a browser.

**Option 2:** serve the folder (recommended):

```
python3 -m http.server 8000      # Windows: python -m http.server 8000
```

then visit [http://localhost:8000](http://localhost:8000).

Click **Get Started**, then sign in with a demo account below.

### Demo accounts

|Role|Username / ID|Password|
|-|-|-|
|Admin|`admin`|`admin123`|
|Staff|`registrar`, `cashier`, `idvalidation`|`staff123`|
|Student|`2412345`|`student123`|

New students can register with a student ID of 7 or more letters/numbers (including at least one digit,
for example `2412345`) and a password of at least 6 characters.

> Tip: to try the whole flow, open one browser window as a \*\*student\*\* and another as \*\*staff\*\*
> (`registrar`). Get a number as the student, then press \*Call next\* as staff and watch the board update.

\---

## Project structure

```
linelift/
├── index.html        Home page, preview section, loading screen and app shell
├── css/
│   └── style.css     Styles (gradient theme, responsive layout, loading screen)
├── js/
│   └── app.js        Queue logic, RBAC permission matrix, calendar, accounts and all views
├── assets/
│   ├── logo-cspc.png     CSPC logo
│   ├── splash-bg.jpg     Loading-screen background
│   └── carla.jpg, dean.jpg, joseph.jpg   Team photos
└── README.md
```

## Technology

* **HTML, CSS and vanilla JavaScript** (no frameworks, no build step).
* **Browser `localStorage`** for data.
* **Web Crypto API** (SHA-256) for password hashing.
* The **LineLift logo** is drawn with inline SVG, and the **Bricolage Grotesque** font is loaded from
Google Fonts.

## How data is stored

This is a front-end prototype, so everything is kept in the browser's `localStorage`:

|Key|What it holds|
|-|-|
|`linelift\_v2`|Today's offices, limits and queue numbers (reset automatically each new day)|
|`linelift\_users2`|User accounts (passwords stored as a SHA-256 hash of `username:password`)|
|`ll\_sess`|The currently signed-in user|
|`linelift\_closed`|Holidays and closure dates (pre-loaded with the 2026 Philippine holidays)|

Each day the app starts with a fresh queue containing a few sample Registrar entries for demonstration.

## Known limitations

* The Data is stored in a single Browser and is not distributed to any devices. A student's number will NOT be on the staff computer.
* Permission checks are done by the browser, and can be overcome by editing the page.
* The former, SHA-256, is a quick hash function, and is not recommended for real production password storage.
* There are no SMS or email notifications yet.

## Data privacy

LineLift only keeps a student's name and ID to run the queue, in line with the Data Privacy Act of 2012.	

## Development team

3rd-year BS Computer Science students, College of Computer Studies, Camarines Sur Polytechnic Colleges:

* Carla Eloisa Relorcasa
* Dean Victor Flores
* Joseph Ryan Peñaflor

© 2026 LineLift

