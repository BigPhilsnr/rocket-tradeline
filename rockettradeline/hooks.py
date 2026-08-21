app_name = "rockettradeline"
app_title = "Rockettradeline"
app_publisher = "philmaxsnr@gmail.com"
app_description = "rocket tradeline"
app_email = "info@rockettradeline.com"
app_license = "mit"
app_logo_url   = "/assets/rockettradeline/logo.png"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "rockettradeline",
		"logo": "/assets/rockettradeline/logo.png",
		"title": "Rockettradeline",
		# "route": "/form",
		# "has_permission": "rockettradeline.api.permission.has_app_permission"
	}
]

homepage = "form"
website_context = {
    "favicon":     "/assets/rockettradeline/logo.png",
    "splash_image": "/assets/rockettradeline/logo.png"
}

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/rockettradeline/css/rockettradeline.css"
app_include_js = "/assets/rockettradeline/js/rockettradeline.js"

# include js, css files in header of web template
# web_include_css = "/assets/rockettradeline/css/rockettradeline.css"
# web_include_js = "/assets/rockettradeline/js/rockettradeline.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "rockettradeline/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "rockettradeline/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Default workspace for users
# default_workspace = "Rocket Tradeline"

# Workspaces
# ----------
# workspaces = {
# 	"Rocket Tradeline": "rockettradeline.rockettradeline.workspace.rockettradeline.rockettradeline"
# }

# Hide standard workspaces
# -------------------------
# Hide all standard Frappe/ERPNext workspaces to show only Rocket Tradeline
# hide_workspaces = [
# 	"Accounting",
# 	"Selling",
# 	"Buying",
# 	"Stock",
# 	"Assets",
# 	"Projects",
# 	"CRM",
# 	"Support",
# 	"HR",
# 	"Payroll",
# 	"Quality",
# 	"Manufacturing",
# 	"Website",
# 	"Utilities",
# 	"Settings",
# 	"Integrations",
# 	"Automation",
# 	"Build",
# 	"Tools"
# ]

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "rockettradeline.utils.jinja_methods",
# 	"filters": "rockettradeline.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "rockettradeline.install.before_install"
after_install = "rockettradeline.setup.after_install"

# Patches
# --------
patches = [
    "rockettradeline.patches.create_customer_additional_fields",
    "rockettradeline.patches.add_customer_flags",
    # "rockettradeline.patches.hide_standard_workspaces"
]

# Uninstallation
# ------------

# before_uninstall = "rockettradeline.uninstall.before_uninstall"
# after_uninstall = "rockettradeline.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "rockettradeline.utils.before_app_install"
# after_app_install = "rockettradeline.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "rockettradeline.utils.before_app_uninstall"
# after_app_uninstall = "rockettradeline.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "rockettradeline.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
#     "Payment Request": {
#         "on_update": "rockettradeline.rockettradeline.doctype.payment_request.payment_request.on_payment_request_update",
#     }
# }

# Scheduled Tasks
# ---------------

scheduler_events = {
	# "all": [
	# 	"rockettradeline.tasks.all"
	# ],
	"cron": {
		"*/1 * * * *": [
			"rockettradeline.tasks.process_email_queue"
		]
	},
	"daily": [
		"rockettradeline.tasks.check_and_send_closing_date_notifications",
		"rockettradeline.tasks.check_and_send_expiry_reminders",
		"rockettradeline.tasks.check_and_resend_pending_au_emails",
		"rockettradeline.tasks.check_and_send_cardholder_removal_notifications",
		"rockettradeline.tasks.check_and_send_removal_confirmations",
		"rockettradeline.tasks.send_au_evidence_upload_digest"
	],
	"hourly": [
		"rockettradeline.tasks.check_and_expire_client_tradelines"
	],
	# "weekly": [
	# 	"rockettradeline.tasks.weekly"
	# ],
	# "monthly": [
	# 	"rockettradeline.tasks.monthly"
	# ],
}


# Testing
# -------

# before_tests = "rockettradeline.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "rockettradeline.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "rockettradeline.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["rockettradeline.utils.before_request"]
# after_request = ["rockettradeline.utils.after_request"]

# Job Events
# ----------
# before_job = ["rockettradeline.utils.before_job"]
# after_job = ["rockettradeline.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"rockettradeline.auth.validate"
# ]

# Ignore CSRF for OAuth callbacks
# --------------------------------
ignore_csrf = [
    "frappe.integrations.doctype.connected_app.connected_app.callback"
]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Website routes
website_route_rules = [
    {"from_route": "/api/tradeline/<path:path>", "to_route": "api/tradeline"}
]

# CORS settings for API
website_context = {
    "favicon": "/assets/rockettradeline/logo.png",
    "splash_image": "/assets/rockettradeline/logo.png"
}


