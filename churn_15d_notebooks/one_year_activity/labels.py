"""Plain-language labels shared by the charts and the Google Doc (v2)."""
OUTCOME = {
    "still renting, paying": "Still renting, paying",
    "still renting, paying (returned some items)": "Still renting, paying (returned a few items)",
    "returned everything, then rented again": "Left, then came back",
    "return request pending": "Asked to return, pickup pending",
    "still renting, unpaid 30+ days": "Has items, stopped paying (30+ days)",
    "left: bought their items": "Left: bought the items",
    "left: returned their items": "Left: returned the items",
}
OUTCOME_ORDER = list(OUTCOME.values())
JUL = {"current on 1 Jul": "Paying on 1 Jul", "all items overdue on 1 Jul": "Not paying on 1 Jul"}
BUCKET = {
    "return flow": "Looked at returning",
    "problems & help": "Had a problem / asked for help",
    "shop / swap / buy": "Shopped, swapped or bought",
    "renew & pay only": "Only renewed or paid",
    "browse only": "Only browsed",
    "no app use": "Didn't open the app",
    "left": "Had already left",
    "no app data": "No app data",
}
BUCKET_HELP = {
    "Looked at returning": "opened the return pages (return screen, reasons, retention offer, pickup slot)",
    "Had a problem / asked for help": "service request, help centre, chatbot, FAQ, dispute or query, dues page, switching autopay off, cancelling",
    "Shopped, swapped or bought": "browsed products, cart, order, swap / upgrade, buy-out, plan merge, relocation, referral",
    "Only renewed or paid": "renewal pages, payments, autopay, tenure, care add-ons, and nothing from the rows above",
    "Only browsed": "opened the app / home page / orders but did none of the above",
    "Didn't open the app": "no app activity that month",
    "Had already left": "left on or before the 1st of the month",
    "No app data": "customer has no MoEngage id, so app use is unknown",
}
GROUP = {"stayer": "Stayers", "leaver": "Leavers", "unpaid": "Stopped paying"}
SIGNAL = {
    "stayers more (also a month earlier)": "More common in stayers",
    "stayers more (last 30 days only)": "More in stayers (last month only)",
    "leavers more (also a month earlier)": "Early warning: higher in leavers a month+ before",
    "leavers more (last 30 days only)": "Higher in leavers only in their last month",
    "no difference": "No real difference",
    "too rare": "Too few customers to tell",
}
MESSAGE = {"Email Delivered": "Email delivered", "SMS Sent": "SMS sent", "Notification Received Android": "Push notification (Android)",
           "Notification Received iOS": "Push notification (iOS)"}
JOURNEY_NAME = {"Buy-out (TTO)": "Buy the items (buy-out)", "Autopay switch-off": "Switch autopay off", "Dues": "Pay pending dues",
                "Swap / upgrade": "Swap / upgrade an item"}

# themes: plain behaviours built from raw MoEngage events (customer did ANY of the events)
THEMES_STAY = {
    "Placed a new order": ["Order Placed"],
    "Reached checkout (order summary)": ["Order Summary Loaded"],
    "Went through a swap / upgrade checkout": ["Swap Order Summary Proceed to Payment Tapped", "Swap Order Summary Screen Loaded",
                                               "Swap Order Summary Page Loaded", "Swap Summary SFD CTA Tapped"],
    "Merged plans into one (CTD)": ["CTD Merger Screen Opened", "CTD Merger Summary Toggle Clicked", "CTD Merger Prorated click Item Card",
                                    "CTD Merger Details Toggle Clicked", "CTD Merger Back Button Clicked", "CTD Merger How Is It Calculated Clicked",
                                    "CTD Merger Prorated Click Summary Tab"],
    "Used an upsell scratch card": ["Upsell Scratch Card Loaded", "Upsell Scratch Card Scratched", "Upsell Scratch Card Redeemed"],
    "Accepted autopay": ["Autopay Pitch Accepted"],
    "Checked the minimum tenure": ["Min Tenure Check Opened", "Min Tenure Check Proceeded", "Min Tenure Check Dismissed"],
    "Picked a delivery slot": ["SFD Selection Success Screen Loaded"],
    "Changed the tenure when renewing": ["Tenure changed on bulk tenure", "Renewal Tenure Selected"],
    "Completed a renewal": ["Renewal Success Page Opened"],
}
THEMES_LEAVE = {
    "Raised a dispute or a query": ["Dispute enrichment selection page Opened", "Dispute enrichment proceed CTA clicked", "Dispute Enrichment Selection Screen Loaded",
                                    "Dispute list proceed tapped", "Disputable Products List Screen Loaded", "Query raise popup for dispute",
                                    "Raise Query CTA clicked", "Raise Query CTA Clicked", "Raise a Query", "Query raised success screen is opened",
                                    "Payments Raise Query CTA Tapped"],
    "Read the FAQ page": ["FAQ Page Opened"],
    "Looked at refunds": ["Refunds List View Page Opened", "Refunds List View Page LOB Filter Interacted", "Refunds List View Page Filter Opened",
                          "Refunds List View Page Filter Applied", "Refund Details Page Opened", "Refund Tracking Details Opened"],
    "Cancelled an order or product": ["Cancelled Products Selected", "Canceled Products Selected", "Cancellation Success Page Opened",
                                      "Product Cancellation Confirmed", "Product Cancellation List Opened", "Order Cancel CTA Tapped"],
    "Opened the account-deletion form": ["Account Deletion Form Opened"],
    "Looked at buying the items (buy-out)": ["TTO Product Selection Loaded", "TTO Product Selected", "TTO Proceed to Checkout",
                                             "TTO Offers and Discounts Page Opened", "TTO Offers and Discounts Applied"],
    "Split a bundle": ["bundle_break_sheet_shown", "bundle_break_confirmed", "bundle_break_abandoned"],
    "Visited the help centre": ["Help Centre Visited"],
    "Used the chatbot": ["Chatbot Fired"],
    "Switched autopay off": ["ACM heads up screen cta cancel autopay clicked", "ACM end mandate cta clicked", "ACM End Mandate status screen loaded"],
    "Raised a service request": ["Product Issue Reported Success Screen", "Report a Product Issue Product Selection Screen Opened"],
    "Viewed subscription / order details": ["Subscription Services Bottomsheet Opened", "Subscription Details Expanded", "Order Details Opened",
                                            "My Orders Page Opened"],
    "Opened address / map pages (often the pickup address)": ["Address Selection Page Opened", "Map Page Opened"],
    "Opened the return pages (part of leaving)": ["Return Products Screen Opened", "Return Products Proceed Clicked", "Return Reason Selected",
                                                  "Retention Pitch Loaded"],
    "Opened the dues page (part of leaving)": ["Outstanding Settlements Page Opened", "Pay Now Button Clicked"],
}
AREA = {  # event families in plain words
    "return flow (circular)": "Returning items", "dues / outstanding (circular)": "Pending dues", "renewal": "Renewal",
    "payments / invoices / refunds": "Payments & refunds", "autopay pitch / settings": "Autopay", "autopay switch-off (ACM)": "Switching autopay off",
    "shopping / checkout": "Shopping", "swap / upgrade": "Swap / upgrade", "buy-out / merge (TTO, CTD)": "Buy-out / plan merge",
    "service request": "Service request", "help / chatbot / FAQ": "Help & FAQ", "dispute / query": "Dispute / query",
    "plan / order cancellation": "Cancelling", "address / map / relocation": "Address / relocation", "delivery / scheduling": "Delivery",
    "orders / subscription view": "Viewing orders", "home / app open": "Opening the app", "surveys / reviews": "Surveys & reviews",
    "care / add-ons (VAS)": "Care add-ons", "tenure change": "Tenure", "referral": "Referral", "login / account": "Login / account",
    "KYC / verification": "KYC", "bundle break": "Splitting a bundle", "video": "Videos", "UNLMTD (other product)": "UNLMTD (other product)",
    "response to our message": "Opened our message", "messages we sent": "Our messages", "other": "Other",
}
