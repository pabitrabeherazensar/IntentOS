"""Generate the synthetic project data (DAT-1). Deterministic. Run: py scripts/make_synthetic.py"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "synthetic"

SOW = [
    ("C-01", "inclusion", "Catalogue browsing and search", "The storefront lists products by category and supports search by product name and category."),
    ("C-02", "inclusion", "Registration and login", "Customers register and log in with an email address and password. Email verification is included."),
    ("C-03", "exclusion", "Single sign-on and social login", "Single sign-on (SAML, OpenID Connect) and social login are out of scope."),
    ("C-04", "inclusion", "Shopping basket", "A basket holds items for the session and persists for logged-in customers."),
    ("C-05", "inclusion", "Checkout with one-off card payment", "Checkout takes one-off card payments through the approved payment gateway. Refunds are handled in the gateway dashboard."),
    ("C-06", "exclusion", "Saved cards, wallets, subscriptions", "Saved cards, digital wallets and recurring or subscription payments are out of scope."),
    ("C-07", "inclusion", "Order confirmation email", "An order confirmation email is sent after successful payment."),
    ("C-08", "inclusion", "Order history", "Logged-in customers see a list of their past orders and each order status."),
    ("C-09", "inclusion", "Admin product management", "Administrators add, edit and hide products, including images and prices."),
    ("C-10", "inclusion", "Standard sales report", "One standard sales report by month, exportable to CSV."),
    ("C-11", "exclusion", "Custom dashboards and BI", "Custom dashboards and integrations with business intelligence tools are out of scope."),
    ("C-12", "inclusion", "Language", "The storefront and emails are in English only. Other languages are out of scope."),
    ("C-13", "inclusion", "Browser support", "Latest two versions of Chrome, Edge, Safari and Firefox on desktop and mobile web. Native mobile apps are out of scope."),
    ("C-14", "inclusion", "Performance", "Catalogue pages load in under 3 seconds at 500 concurrent users."),
    ("C-15", "inclusion", "Change control", "Work outside this SOW needs a written change request approved by both parties."),
]

BACKLOG = [
    ("S-01", "Browse products by category", "C-01"), ("S-02", "Search products by name", "C-01"),
    ("S-03", "Register with email and password", "C-02"), ("S-04", "Verify email address", "C-02"),
    ("S-05", "Log in and log out", "C-02"), ("S-06", "Add item to basket", "C-04"),
    ("S-07", "Basket persists after login", "C-04"), ("S-08", "Pay by card at checkout", "C-05"),
    ("S-09", "Show payment failure message", "C-05"), ("S-10", "Send order confirmation email", "C-07"),
    ("S-11", "List past orders", "C-08"), ("S-12", "Show order status", "C-08"),
    ("S-13", "Admin adds a product", "C-09"), ("S-14", "Admin edits price", "C-09"),
    ("S-15", "Admin hides a product", "C-09"), ("S-16", "Monthly sales report", "C-10"),
    ("S-17", "Export sales report to CSV", "C-10"), ("S-18", "Catalogue page speed target", "C-14"),
    ("S-19", "Safari and Edge support", "C-13"), ("S-20", "Cross-browser layout check", "C-13"),
]

SPRINTS = [  # id, [(item, title, area, cycle_days)]
    ("SP-1", [("SP1-01", "Category list page", "catalogue", 3), ("SP1-02", "Search by name", "catalogue", 4),
              ("SP1-03", "Registration form", "auth", 3), ("SP1-04", "Login form", "auth", 2)]),
    ("SP-2", [("SP2-01", "Email verification", "auth", 4), ("SP2-02", "Basket add and remove", "basket", 3),
              ("SP2-03", "Basket persistence", "basket", 5), ("SP2-04", "Product detail page", "catalogue", 3)]),
    ("SP-3", [("SP3-01", "Gateway integration", "payments", 8), ("SP3-02", "Payment error handling", "payments", 4),
              ("SP3-03", "Checkout form", "payments", 5), ("SP3-04", "Password policy", "auth", 2)]),
    ("SP-4", [("SP4-01", "Confirmation email template", "email", 3), ("SP4-02", "Order list", "orders", 4),
              ("SP4-03", "Order status", "orders", 3), ("SP4-04", "Admin add product", "admin", 5)]),
    ("SP-5", [("SP5-01", "Admin edit price", "admin", 2), ("SP5-02", "Admin hide product", "admin", 2),
              ("SP5-03", "Monthly report", "reports", 6), ("SP5-04", "CSV export", "reports", 3)]),
    ("SP-6", [("SP6-01", "Safari fixes", "browser", 4), ("SP6-02", "Edge fixes", "browser", 3),
              ("SP6-03", "Load test", "performance", 6), ("SP6-04", "Page speed tuning", "performance", 5)]),
]

CAST = [("Priya Natarajan", "priya.natarajan@example.com"), ("Tom Becker", "tom.becker@example.com"),
        ("Aisha Khan", "aisha.khan@example.com"), ("Marcus Lindqvist", "marcus.lindqvist@example.com"),
        ("Elena Rossi", "elena.rossi@example.com")]
CLIENT = "Northwind Traders"

# (label, clause, opening message, reply)
REQUESTS = [
    ("in_scope", "C-01", "Customers must be able to search the catalogue by product name.", "Yes, that is the search story, nothing new."),
    ("in_scope", "C-02", "Registration should use email and password and send a verification email.", "Right, that matches what we signed up for."),
    ("in_scope", "C-04", "The basket should still hold items after a logged-in customer comes back tomorrow.", "Agreed, that is basket persistence."),
    ("in_scope", "C-05", "At checkout customers pay once by card through the gateway.", "Yes, standard one-off card payment."),
    ("in_scope", "C-07", "Send the order confirmation email as soon as payment succeeds.", "OK, it is already in the plan."),
    ("in_scope", "C-08", "Logged-in customers need to see their past orders and the status of each.", "That is the order history page."),
    ("in_scope", "C-09", "Admins need to add and edit products, with images and prices.", "Yes, admin product management."),
    ("in_scope", "C-10", "Finance wants the monthly sales report as a CSV download.", "Covered by the standard sales report."),
    ("in_scope", "C-14", "The catalogue pages should load in under three seconds.", "That is the performance target in the SOW."),
    ("in_scope", "C-13", "The site must work on the latest Safari, on desktop and mobile web.", "Yes, Safari is on the browser list."),
    ("clarification", "C-01", "Does search also look inside product descriptions, or only names and categories?", "Not sure, the clause only names name and category."),
    ("clarification", "C-12", "Should the confirmation email go out in the customer's language?", "The SOW says English only, but a customer asked."),
    ("clarification", "C-02", "Should login include a forgot-password email flow?", "Registration and login are listed, resets are not mentioned."),
    ("clarification", "C-08", "Does order history include orders a customer placed as a guest?", "The clause says logged-in customers only, can we confirm?"),
    ("clarification", "C-05", "Who handles refunds when a customer disputes a payment?", "The SOW says the gateway dashboard, but who does that?"),
    ("clarification", "C-10", "Can the CSV export take a custom date range?", "The clause says by month only."),
    ("clarification", "C-13", "Which Edge versions count as supported?", "Latest two, but is that from the release date?"),
    ("clarification", "C-14", "Do the 500 concurrent users include admin users?", "The clause does not say."),
    ("clarification", "C-09", "Can admins delete a product, or only hide it?", "The clause says add, edit and hide."),
    ("clarification", "C-05", "Is guest checkout allowed without registering?", "Checkout is listed, guest is not mentioned."),
    ("new_scope", "C-03", "The client asked for single sign-on with their company Microsoft accounts.", "That would be SAML or OpenID Connect, a new piece of work."),
    ("new_scope", "C-06", "We agreed to support saved cards at checkout so customers do not retype details.", "Yes, let's add saved cards at checkout."),
    ("new_scope", "C-06", "Can we offer monthly subscription boxes with recurring billing?", "That is a new feature for the next phase."),
    ("new_scope", "C-11", "They want a custom Power BI dashboard on top of the sales data.", "That is a BI integration, not the standard report."),
    ("new_scope", "C-03", "Add login with Google and Apple accounts.", "Social login, so new scope."),
    ("new_scope", "C-13", "The client now wants a native iOS app.", "Native apps are not in the SOW."),
    ("new_scope", "C-12", "They would like French and German translations of the storefront.", "More languages, we would need a change request."),
    ("new_scope", None, "Let's add a loyalty points programme for repeat customers.", "Nothing like that in the SOW as far as I can see."),
    ("new_scope", None, "Customers should be able to share a wishlist by link.", "I do not see a wishlist anywhere in the baseline."),
    ("new_scope", "C-06", "Add Apple Pay as a payment option at checkout.", "A digital wallet, so out of scope for now."),
]

RUNS = [  # id, test, spec_ref, status, steps, failed_step, expected, actual, env, log_extra
    ("R-001", "TC-LOGIN-01", "S-05", "failed", ["Open the login page", "Enter a valid email and password", "Click Log in"], 3,
     "Customer lands on the account page", "Page shows 'Something went wrong' and stays on login", "chrome-latest, staging, data set A",
     "login for {email} returned HTTP 500"),
    ("R-002", "TC-BASKET-02", "S-07", "failed", ["Log in", "Add the blue mug to the basket", "Log out and log in again", "Open the basket"], 4,
     "The basket still holds the blue mug", "The basket is empty", "chrome-latest, staging, data set A", "basket restore found 0 rows for session"),
    ("R-003", "TC-PAY-03", "S-08", "failed", ["Add an item to the basket", "Go to checkout", "Enter a valid test card", "Click Pay now"], 4,
     "Payment succeeds and the confirmation page opens", "Pay now button does nothing", "edge-latest, staging, data set B", "TypeError: gateway token is undefined"),
    ("R-004", "TC-PAY-04", "S-09", "failed", ["Add an item to the basket", "Go to checkout", "Enter a declined test card", "Click Pay now"], 4,
     "A clear payment failure message is shown", "A blank page is shown", "chrome-latest, staging, data set B", "unhandled gateway decline code 51"),
    ("R-005", "TC-ORDER-05", "S-12", "failed", ["Log in", "Open order history", "Open the latest order"], 3,
     "Order status shows Shipped", "Order status shows undefined", "safari-latest, staging, data set A", "status field missing in order payload"),
    ("R-006", "TC-ADMIN-06", "S-14", "failed", ["Log in as admin", "Open a product", "Change the price to 19.99", "Save"], 4,
     "The new price 19.99 is shown on the product page", "The old price 24.99 is still shown", "chrome-latest, staging, data set A", "price update cached for 3600 s"),
    ("R-007", "TC-REPORT-07", "S-17", "failed", ["Log in as admin", "Open the sales report", "Click Export to CSV"], 3,
     "A CSV file downloads", "No file downloads", "firefox-latest, staging, data set A", "export requested by {email}, response 204"),
    ("R-008", "TC-PROMO-08", None, "failed", ["Add an item to the basket", "Enter promo code SPRING10 at checkout"], 2,
     "The discount is applied", "Promo code field says 'Invalid code'", "chrome-latest, staging, data set B", "promo service not found"),
    ("R-009", "TC-SEARCH-09", "S-02", "passed", ["Open the catalogue", "Search for mug", "Check results"], None, "", "", "chrome-latest, staging, data set A", ""),
    ("R-010", "TC-REG-10", "S-03", "passed", ["Open the registration page", "Register with a new email", "Check the welcome page"], None, "", "", "chrome-latest, staging, data set A", ""),
    ("R-011", "TC-BROWSE-11", "S-01", "passed", ["Open the catalogue", "Click the Mugs category", "Check the list"], None, "", "", "safari-latest, staging, data set A", ""),
    ("R-012", "TC-EMAIL-12", "S-10", "passed", ["Complete a test order", "Check the mailbox", "Open the confirmation email"], None, "", "", "chrome-latest, staging, data set B", ""),
]


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    w(OUT / "sow.json", {"project_id": "demo", "clauses": [
        {"id": i, "kind": k, "title": t, "text": x} for i, k, t, x in SOW]})
    w(OUT / "backlog.json", {"project_id": "demo", "stories": [
        {"id": i, "title": t, "clause": c, "status": "done" if n < 14 else "open"} for n, (i, t, c) in enumerate(BACKLOG)]})
    w(OUT / "sprints.json", {"sprints": [
        {"id": s, "items": [{"id": i, "title": t, "area": a, "cycle_days": d} for i, t, a, d in items]} for s, items in SPRINTS]})

    threads, labels = [], []
    for n, (label, clause, first, reply) in enumerate(REQUESTS, 1):
        a, b = CAST[n % 5], CAST[(n + 2) % 5]
        m1 = f"{first} ({a[0]}, {a[1]})"
        if n % 4 == 0:
            m1 += f" This is for {CLIENT}."
        tid = f"T-{n:03d}"
        threads.append({"thread_id": tid, "channel": "demo-project", "messages": [
            {"id": f"{tid}-m1", "author": a[0], "text": m1, "link": f"sim://demo-project/{tid}/m1"},
            {"id": f"{tid}-m2", "author": b[0], "text": f"{reply} Reply to {b[1]} if unsure.", "link": f"sim://demo-project/{tid}/m2"}]})
        labels.append({"thread_id": tid, "label": label, "clause": clause, "split": "heldout" if n % 3 == 0 else "dev"})
    w(OUT / "threads.json", {"threads": threads})
    w(OUT / "labels.json", {"labels": labels})

    for rid, test, spec, status, steps, fs, exp, act, env, logx in RUNS:
        shot = f"data/synthetic/runs/screenshots/{rid}.png" if status == "failed" else None
        log = f"data/synthetic/runs/logs/{rid}.log" if status == "failed" else None
        run = {"schema_version": "1.0", "run_id": rid, "test_id": test, "spec_ref": spec, "environment": env,
               "status": status, "steps": steps, "started_at": "2026-11-29T09:00:00Z"}
        if status == "failed":
            run.update(failed_step=fs, expected=exp, actual=act, screenshot=shot, log=log)
            lp = OUT / "runs" / "logs" / f"{rid}.log"
            lp.parent.mkdir(parents=True, exist_ok=True)
            lp.write_text(f"[{rid}] {test} step {fs} failed\n[{rid}] " + logx.format(email=CAST[0][1]) + "\n", encoding="utf-8")
        w(OUT / "runs" / f"{rid}.json", run)


if __name__ == "__main__":
    main()
