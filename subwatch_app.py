"""SubWatch - Subscription Tracker (Phase 3: Gradio screen and JSON file storage)."""
import json
import math
import os
from datetime import datetime, date

import gradio as gr

SAVE_FOLDER = "saved_profiles"   # folder where each student's JSON file is stored

# ---------- Validation functions ----------

def validate_text(text_entered_by_user, error_message_if_blank):
    """Used for student name, student ID and service name.
    Removes extra spaces and rejects blank text."""
    cleaned_text = str(text_entered_by_user).strip()
    if cleaned_text == "":
        raise ValueError(error_message_if_blank)
    return cleaned_text

def validate_positive_number(number_text_entered_by_user, error_message_if_invalid):
    """Used for monthly budget and subscription price.
    Converts the typed text to a number and rejects anything that is
    not a number, is zero or negative, or is infinite."""
    try:
        number_value = float(number_text_entered_by_user)
    except ValueError:
        raise ValueError(error_message_if_invalid)
    if not math.isfinite(number_value) or number_value <= 0:
        raise ValueError(error_message_if_invalid)
    return number_value

def validate_renewal_date(renewal_date_text_entered_by_user):
    """Checks the typed renewal date is a real date written as YYYY-MM-DD."""
    cleaned_date_text = str(renewal_date_text_entered_by_user).strip()
    try:
        datetime.strptime(cleaned_date_text, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Enter the date as YYYY-MM-DD.")
    return cleaned_date_text

# ---------- Classes ----------

class SubscriptionTracker:
    """Holds one student's subscriptions and works out costs and alerts."""

    MONTHLY_COST_MULTIPLIER_BY_CYCLE = {
        "weekly": 52 / 12,
        "monthly": 1,
        "yearly": 1 / 12,
    }

    def __init__(self, student_name_text, student_id_text, monthly_budget_text):
        student_name = validate_text(student_name_text, "Enter the student name.")
        student_id = validate_text(student_id_text, "Enter the student ID.")
        monthly_budget_aed = validate_positive_number(
            monthly_budget_text, "Enter a valid budget greater than zero.")
        self.student_details = (student_name, student_id)   # tuple: fixed details
        self.monthly_budget_aed = monthly_budget_aed
        self.subscriptions_list = []                         # list of dictionaries

    def add_subscription(self, service_name_text, price_text, billing_cycle_text,
                         renewal_date_text):
        """Validate everything first, then add. A bad entry changes nothing."""
        service_name = validate_text(service_name_text, "Enter the service name.")
        price_aed = validate_positive_number(
            price_text, "Enter a numeric price greater than zero.")
        if billing_cycle_text not in self.MONTHLY_COST_MULTIPLIER_BY_CYCLE:
            raise ValueError("Choose a billing cycle.")
        renewal_date = validate_renewal_date(renewal_date_text)
        self.subscriptions_list.append({
            "service_name": service_name,
            "price_aed": price_aed,
            "billing_cycle": billing_cycle_text,
            "renewal_date": renewal_date,
        })

    def monthly_cost_aed(self, price_aed, billing_cycle):
        """Convert one subscription's price to its cost per month."""
        return price_aed * self.MONTHLY_COST_MULTIPLIER_BY_CYCLE[billing_cycle]

    def total_monthly_spend_aed(self):
        """Add up the monthly cost of every subscription in the list."""
        total_spend_aed = 0
        for one_subscription in self.subscriptions_list:
            total_spend_aed += self.monthly_cost_aed(
                one_subscription["price_aed"], one_subscription["billing_cycle"])
        return round(total_spend_aed, 2)

    def renewal_status(self, renewal_date_text, today_date):
        """Overdue, Renews soon (0 to 7 days away) or OK."""
        renewal_date = datetime.strptime(renewal_date_text, "%Y-%m-%d").date()
        days_until_renewal = (renewal_date - today_date).days
        if days_until_renewal < 0:
            return "Overdue"
        elif days_until_renewal <= 7:
            return "Renews soon"
        else:
            return "OK"

    def warning_limit(self):
        """Fraction of the budget where the 'Near limit' warning starts."""
        return 1.00

    def budget_status(self):
        """Compare the total monthly spend with the monthly budget."""
        total_spend_aed = self.total_monthly_spend_aed()
        budget_aed = round(self.monthly_budget_aed, 2)
        if total_spend_aed > budget_aed:
            return "Over budget"
        elif total_spend_aed == budget_aed:
            return "Reached limit"
        elif total_spend_aed >= self.warning_limit() * budget_aed:
            return "Near limit"
        else:
            return "Within budget"

    # ----- NEW in Phase 3: file storage -----

    def save_profile(self):
        """Write this student's profile to saved_profiles/<student ID>.json."""
        os.makedirs(SAVE_FOLDER, exist_ok=True)
        student_name, student_id = self.student_details
        profile_data = {
            "student_name": student_name,
            "student_id": student_id,
            "monthly_budget_aed": self.monthly_budget_aed,
            "subscriptions_list": self.subscriptions_list,
        }
        file_path = os.path.join(SAVE_FOLDER, student_id + ".json")
        with open(file_path, "w") as profile_file:
            json.dump(profile_data, profile_file, indent=4)
        return file_path

    @classmethod
    def load_profile(cls, student_id_text):
        """Read saved_profiles/<student ID>.json and rebuild the tracker."""
        student_id = validate_text(student_id_text, "Enter the student ID.")
        file_path = os.path.join(SAVE_FOLDER, student_id + ".json")
        if not os.path.exists(file_path):
            raise ValueError("No saved profile for this ID.")
        with open(file_path, "r") as profile_file:
            profile_data = json.load(profile_file)
        loaded_tracker = cls(profile_data["student_name"],
                             profile_data["student_id"],
                             profile_data["monthly_budget_aed"])
        for saved_subscription in profile_data["subscriptions_list"]:
            loaded_tracker.add_subscription(saved_subscription["service_name"],
                                            saved_subscription["price_aed"],
                                            saved_subscription["billing_cycle"],
                                            saved_subscription["renewal_date"])
        return loaded_tracker


class StudentTracker(SubscriptionTracker):
    """Student version: warns earlier, at 90% of the budget."""

    def warning_limit(self):
        return 0.90

# ---------- Helpers that prepare what the screen shows ----------

TABLE_HEADERS = ["Service", "Price (AED)", "Billing cycle",
                 "Monthly cost (AED)", "Renews on", "Renewal status"]
SUMMARY_PLACEHOLDER = "Click **Show summary** to see the total and budget status."

def build_table_rows(tracker):
    """Turn the subscriptions list into rows for the table on the screen."""
    if tracker is None:
        return []
    today_date = date.today()
    table_rows = []
    for one_subscription in tracker.subscriptions_list:
        monthly_cost = tracker.monthly_cost_aed(one_subscription["price_aed"],
                                                one_subscription["billing_cycle"])
        table_rows.append([
            one_subscription["service_name"],
            f"{one_subscription['price_aed']:.2f}",
            one_subscription["billing_cycle"],
            f"{monthly_cost:.2f}",
            one_subscription["renewal_date"],
            tracker.renewal_status(one_subscription["renewal_date"], today_date),
        ])
    return table_rows

def build_summary_text(tracker):
    """Write the summary shown under the table."""
    student_name, student_id = tracker.student_details
    return (f"**Student:** {student_name} ({student_id})  \n"
            f"**Monthly budget:** AED {tracker.monthly_budget_aed:.2f}  \n"
            f"**Total monthly spend:** AED {tracker.total_monthly_spend_aed():.2f}  \n"
            f"**Budget status:** {tracker.budget_status()}")

# ---------- Functions run when each button is clicked ----------
# Every function returns 4 things, in this order:
# (tracker to keep, status message, table rows, summary text)

def start_profile_click(student_name_text, student_id_text, monthly_budget_text,
                        current_tracker):
    try:
        new_tracker = StudentTracker(student_name_text, student_id_text,
                                     monthly_budget_text)
    except ValueError as error_message:
        return (current_tracker, f"Error: {error_message}",
                build_table_rows(current_tracker), gr.update())
    return (new_tracker, f"Profile started for {new_tracker.student_details[0]}.",
            build_table_rows(new_tracker), SUMMARY_PLACEHOLDER)

def add_subscription_click(service_name_text, price_text, billing_cycle_text,
                           renewal_date_text, current_tracker):
    if current_tracker is None:
        return (current_tracker, "Error: Start a profile first.", [], gr.update())
    try:
        current_tracker.add_subscription(service_name_text, price_text,
                                         billing_cycle_text, renewal_date_text)
    except ValueError as error_message:
        return (current_tracker, f"Error: {error_message}",
                build_table_rows(current_tracker), gr.update())
    return (current_tracker, f"{service_name_text.strip()} added.",
            build_table_rows(current_tracker), SUMMARY_PLACEHOLDER)

def show_summary_click(current_tracker):
    if current_tracker is None:
        return (current_tracker, "Error: Start a profile first.", [], gr.update())
    if len(current_tracker.subscriptions_list) == 0:
        return (current_tracker, "Error: Add a subscription first.",
                build_table_rows(current_tracker), gr.update())
    return (current_tracker, "Summary ready.", build_table_rows(current_tracker),
            build_summary_text(current_tracker))

def save_profile_click(current_tracker):
    if current_tracker is None:
        return (current_tracker, "Error: Start a profile first.", [], gr.update())
    saved_file_path = current_tracker.save_profile()
    return (current_tracker, f"Profile saved to {saved_file_path}.",
            build_table_rows(current_tracker), gr.update())

def load_profile_click(student_id_text, current_tracker):
    try:
        loaded_tracker = StudentTracker.load_profile(student_id_text)
    except ValueError as error_message:
        return (current_tracker, f"Error: {error_message}",
                build_table_rows(current_tracker), gr.update())
    return (loaded_tracker, f"Profile loaded for {loaded_tracker.student_details[0]}.",
            build_table_rows(loaded_tracker), SUMMARY_PLACEHOLDER)

# ---------- The Gradio screen ----------

with gr.Blocks(title="SubWatch") as subwatch_screen:
    gr.Markdown("# SubWatch: Subscription Tracker")
    current_tracker_state = gr.State(None)   # remembers the tracker between clicks

    with gr.Row():
        with gr.Column(scale=2):
            student_name_box = gr.Textbox(label="Student name")
            student_id_box = gr.Textbox(label="Student ID")
            monthly_budget_box = gr.Textbox(label="Monthly budget (AED)")
            start_profile_button = gr.Button("Start profile")

            service_name_box = gr.Textbox(label="Service name")
            price_box = gr.Textbox(label="Price (AED)")
            billing_cycle_dropdown = gr.Dropdown(
                ["monthly", "weekly", "yearly"], value="monthly", label="Billing cycle")
            renewal_date_box = gr.Textbox(label="Renewal date (YYYY-MM-DD)")
            add_subscription_button = gr.Button("Add subscription")

            show_summary_button = gr.Button("Show summary")
            save_profile_button = gr.Button("Save profile")
            load_profile_button = gr.Button("Load profile")

        with gr.Column(scale=3):
            status_box = gr.Textbox(label="Status message", interactive=False)
            subscriptions_table = gr.Dataframe(
                headers=TABLE_HEADERS, value=[], interactive=False,
                label="Subscriptions")
            summary_markdown = gr.Markdown(SUMMARY_PLACEHOLDER)

    screen_outputs = [current_tracker_state, status_box, subscriptions_table,
                      summary_markdown]

    start_profile_button.click(
        start_profile_click,
        inputs=[student_name_box, student_id_box, monthly_budget_box,
                current_tracker_state],
        outputs=screen_outputs)
    add_subscription_button.click(
        add_subscription_click,
        inputs=[service_name_box, price_box, billing_cycle_dropdown,
                renewal_date_box, current_tracker_state],
        outputs=screen_outputs)
    show_summary_button.click(
        show_summary_click, inputs=[current_tracker_state], outputs=screen_outputs)
    save_profile_button.click(
        save_profile_click, inputs=[current_tracker_state], outputs=screen_outputs)
    load_profile_button.click(
        load_profile_click, inputs=[student_id_box, current_tracker_state],
        outputs=screen_outputs)

if __name__ == "__main__":
    subwatch_screen.launch()
