TRACKSURE DJANGO PROJECT

Requirements: Python 3.10+ and Django.

Windows PowerShell setup:
1. Extract this ZIP.
2. Open PowerShell in the folder containing manage.py.
3. (Optional but recommended) create a virtual environment:
   python -m venv .venv
   .venv\Scripts\Activate.ps1
4. Install Django:
   python -m pip install -r requirements.txt
5. Apply migrations:
   python manage.py migrate
6. Start the server:
   python manage.py runserver
7. Open http://127.0.0.1:8000/

Routes:
Login: http://127.0.0.1:8000/login/
Signup: http://127.0.0.1:8000/signup/
Home (login required): http://127.0.0.1:8000/
Shipment status: http://127.0.0.1:8000/shipment-status/
Missing shipment form: http://127.0.0.1:8000/report-missing-shipment/

Project structure:
manage.py                  Django management entry point
tracksure_project/         Project settings and root URL configuration
tracker/views.py           Views for the three pages
tracker/urls.py             Routes for each page
tracker/templates/tracker/ HTML templates converted to Django templates
tracker/static/tracker/    CSS and JavaScript files

Note: The shipment record and report confirmation are demonstration-only. The current form's JavaScript validates and displays a demo reference in the browser; it does not save submissions to a database or connect to a live carrier API. Images remain externally hosted by Unsplash.

AUTHENTICATION AND ROLES:
- Create an account at /signup/. New public accounts receive the Customer role automatically.
- Successful signup and login redirect to the home page.
- Use the Logout button to end the session.
- Customer accounts can access home, shipment status and the missing shipment form.
- Shipment report list, detail, edit and delete pages are restricted to Staff-group members or superusers.
- To grant Staff access, sign in to /admin/ as a superuser, create a Group named Staff, and add the required user to it.
- Existing shipment records are retained in db.sqlite3. Do not delete this database file.
- Run "python manage.py migrate" once to create Django authentication tables. Existing shipment records are not deleted.


SESSION AND COOKIE IMPLEMENTATION:
- The project uses Django's built-in database-backed session framework.
- SESSION_COOKIE_AGE is set to 7 days; the session expires when the browser closes.
- On the home page, visit_count is increased and stored in request.session.
- last_page is also stored in the session as an example of session-based information.
- A cookie named tracksure_last_visit stores the last recorded home-page visit date in the browser for 30 days.
- The home page displays the current session visit count and the previous visit date from the cookie.
- The cookie is HttpOnly and uses SameSite=Lax.
- Django's logout() flushes the session, so session data is cleared when the user logs out.
- The cookie is separate from the login session and remains until it expires or is cleared by the browser.
