# LineLift

Web-based queue and appointment management system for CSPC campus offices
(Registrar, Cashier, ID Validation).

## Run it

Open `index.html` in a browser, or serve the folder:

&#x20;   python3 -m http.server 8000     # then visit http://localhost:8000


## Demo accounts

|Role|Username / ID|Password|
|-|-|-|
|Admin|admin|admin123|
|Staff|registrar, cashier, idvalidation|staff123|
|Student|2412345|student123|

Students can register their own account (student role only).

## Structure

* `index.html` - dashboard, loading screen and app shell
* `css/style.css` - styles (gradient theme, responsive layout)
* `js/app.js` - queue logic, RBAC permission matrix, calendar, views
* `assets/` - CSPC logo, team photos, loading-screen background

## 

