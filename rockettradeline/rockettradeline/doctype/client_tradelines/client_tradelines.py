# Copyright (c) 2025, RocketTradeline and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime, flt


class ClientTradelines(Document):
    def before_insert(self):
        """Set default values before inserting"""
        if not self.title:
            self.title = f"CT-{self.customer}-{self.tradeline}-{now_datetime().strftime('%Y%m%d%H%M%S')}"
        
        if not self.created_date:
            self.created_date = now_datetime()
        
        # Set customer name from customer document
        if self.customer and not self.customer_name:
            customer_doc = frappe.get_doc("Customer", self.customer)
            self.customer_name = customer_doc.customer_name
        
        # Set tradeline name from tradeline document
        if self.tradeline and not self.tradeline_name:
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            self.tradeline_name = f"{tradeline_doc.bank} - {tradeline_doc.credit_limit}"
        
        # Calculate amounts
        self.calculate_amounts()
    
    def after_insert(self):
        """Recalculate tradeline remaining spots after inserting new client tradeline"""
        self.recalculate_tradeline_remaining_spots()
    
    def on_trash(self):
        """Recalculate tradeline remaining spots before deleting client tradeline"""
        # Store tradeline name before deletion
        self._tradeline_for_recalc = self.tradeline
    
    def after_delete(self):
        """Recalculate tradeline remaining spots after deleting client tradeline"""
        if hasattr(self, '_tradeline_for_recalc') and self._tradeline_for_recalc:
            self.recalculate_tradeline_remaining_spots_by_tradeline(self._tradeline_for_recalc)
            
    def swap(self, new_tradeline):
        """Swap the tradeline associated with this client tradeline"""
        if not new_tradeline:
            frappe.throw("New tradeline must be specified for swap")

        old_tradeline = self.tradeline
        old_tradeline_name = self.tradeline_name
        # if old_tradeline == new_tradeline:
        #     frappe.throw("New tradeline must be different from the current tradeline")

        # Track status before swap so we can tell whether the on_update status-change
        # handler already fired the AU assignment email (it won't if the client
        # tradeline was already "Pending AU" before the swap).
        status_before_swap = self.status

        # Update to new tradeline
        self.tradeline = new_tradeline

        # Update tradeline name
        tradeline_doc = frappe.get_doc("Tradeline", new_tradeline)
        self.tradeline_name = f"{tradeline_doc.bank} - {tradeline_doc.credit_limit}"
        self.swapped = 1
        self.swapped_on = now_datetime()
        self.expiry_date = None  # Reset expiry date on swap
        self.status ="Pending AU"

        # Keep a record of the tradeline being replaced so the admin "Purchased
        # Tradeline" page can show swap history (previous + new tradeline), and
        # append to a running swap history log.
        if old_tradeline and old_tradeline != new_tradeline:
            self.previous_tradeline = old_tradeline
            self.previous_tradeline_name = old_tradeline_name

            history_entry = (
                f"{now_datetime().strftime('%Y-%m-%d %H:%M:%S')}: "
                f"Swapped from {old_tradeline_name or old_tradeline} ({old_tradeline}) "
                f"to {self.tradeline_name} ({new_tradeline})"
            )
            self.swap_history = (
                f"{self.swap_history}\n{history_entry}" if self.swap_history else history_entry
            )

        self.save(ignore_permissions=True)

        # Recalculate remaining spots for both old and new tradelines
        self.recalculate_tradeline_remaining_spots_by_tradeline(old_tradeline)
        self.recalculate_tradeline_remaining_spots_by_tradeline(new_tradeline)

        # Explicitly send the AU assignment notification (and any other order
        # notification) for the new tradeline/seller. The status-change handler
        # in on_update only fires when the status transitions into "Pending AU",
        # which does NOT happen here if the record was already "Pending AU"
        # before the swap - so we must trigger it directly for every swap.
        if not self.is_external:
            try:
                self.send_au_assignment_email()
            except Exception as e:
                frappe.log_error(
                    f"Failed to send AU assignment notification after swap for client tradeline {self.name}: {str(e)}",
                    "AU Assignment Notification Error (Swap)"
                )
        else:
            print(f"Skipped AU assignment notification for external import: {self.name}")

        return f"Client Tradeline {self.name} swapped to Tradeline {new_tradeline} successfully"
    
    def validate(self):
        """Validate client tradeline data"""
        if flt(self.quantity) <= 0:
            frappe.throw("Quantity must be greater than zero")
        
        if flt(self.unit_price) < 0:
            frappe.throw("Unit price cannot be negative")
        
        # Validate discount
        self.validate_discount()
        
        # Calculate amounts
        self.calculate_amounts()
    
    def validate_discount(self):
        """Validate discount values"""
        if self.discount_type:
            if not self.discount_value:
                frappe.throw("Discount value is required when discount type is selected")
            
            if flt(self.discount_value) < 0:
                frappe.throw("Discount value cannot be negative")
            
            if self.discount_type == "Percentage":
                if flt(self.discount_value) > 100:
                    frappe.throw("Percentage discount cannot exceed 100%")
            elif self.discount_type == "Amount":
                subtotal = flt(self.quantity) * flt(self.unit_price)
                if flt(self.discount_value) > subtotal:
                    frappe.throw(f"Discount amount cannot exceed subtotal of {subtotal}")
    
    def calculate_amounts(self):
        """Calculate subtotal, discount amount, and total amount"""
        if not self.quantity or not self.unit_price:
            return
        
        # Calculate subtotal
        self.subtotal = flt(self.quantity) * flt(self.unit_price)
        
        # Calculate discount amount
        self.discount_amount = 0
        if self.discount_type and self.discount_value:
            if self.discount_type == "Percentage":
                self.discount_amount = (flt(self.subtotal) * flt(self.discount_value)) / 100
            elif self.discount_type == "Amount":
                self.discount_amount = flt(self.discount_value)
        
        # Calculate total amount (subtotal - discount)
        self.total_amount = flt(self.subtotal) - flt(self.discount_amount)
        
        # Ensure total amount doesn't go below zero
        if self.total_amount < 0:
            self.total_amount = 0
    
    def on_update(self):
        """Handle status changes and recalculate tradeline remaining spots"""
        if self.has_value_changed("status"):
            self.handle_status_change()
        
        # Recalculate remaining spots for the attached tradeline when status changes
        if self.has_value_changed("status") or (self.has_value_changed("quantity") and self.status != "Refund Requested"):
            self.recalculate_tradeline_remaining_spots_v2()
    
    def recalculate_tradeline_remaining_spots_v2(self):
        """Use centralized spots calculation utility"""
        try:
            from rockettradeline.utils.tradeline_spots import recalculate_spots_from_client_tradeline
            
            # Recalculate spots for the tradeline
            recalculate_spots_from_client_tradeline(self.name)
            
        except Exception as e:
            frappe.log_error(
                f"Error recalculating tradeline spots for client tradeline {self.name}: {str(e)}",
                "Client Tradeline Spots Recalculation Error"
            )
    
    def handle_status_change(self):
        """Handle client tradeline status changes"""
        # Get old status from database
        old_status = self.get_doc_before_save().status if self.get_doc_before_save() else None
        
        if self.status == "Completed" and not self.completion_date:
            self.completion_date = frappe.utils.today()
        
        elif self.status == "Cancelled":
            self.add_comment("Comment", f"Client tradeline cancelled on {frappe.utils.today()}")
        
        elif old_status != "Pending AU" and self.status == "Pending AU":
            # Send AU assignment notification email to cardholder (only if not external import)
            if not self.is_external:
                try:
                    self.send_au_assignment_email()
                    print(f"AU assignment notification processed for client tradeline {self.name}")
                except Exception as e:
                    frappe.log_error(
                        f"Failed to send AU assignment notification for client tradeline {self.name}: {str(e)}", 
                        "AU Assignment Notification Error"
                    )
            else:
                print(f"Skipped AU assignment notification for external import: {self.name}")
        
        elif self.status == "Refund Requested":
            # Send refund request notification email to admin (only if not external import)
            if not self.is_external:
                try:
                    self.send_refund_request_notification_email()
                    print(f"Refund request notification processed for client tradeline {self.name}")
                except Exception as e:
                    frappe.log_error(
                        f"Failed to send refund request notification for client tradeline {self.name}: {str(e)}", 
                        "Refund Request Notification Error"
                    )
            else:
                print(f"Skipped refund request notification for external import: {self.name}")
        
        elif self.status == "Active":
            # Check if status changed from "Refund Requested" to "Active"
            if old_status == "Refund Requested":
                # Send Non-Posting Assistance Resolution email
                if not self.is_external:
                    try:
                        self.send_non_posting_resolution_email()
                        print(f"Non-Posting Assistance Resolution email sent for client tradeline {self.name}")
                    except Exception as e:
                        frappe.log_error(
                            f"Failed to send Non-Posting Assistance Resolution email for client tradeline {self.name}: {str(e)}", 
                            "Non-Posting Resolution Email Error"
                        )
                else:
                    print(f"Skipped Non-Posting Assistance Resolution email for external import: {self.name}")
            else:
                # Send active status notification email to customer (only if not external import)
                if not self.is_external:
                    try:
                        self.send_active_status_notification_email()
                        print(f"Active status notification processed for client tradeline {self.name}")
                    except Exception as e:
                        frappe.log_error(
                            f"Failed to send active status notification for client tradeline {self.name}: {str(e)}", 
                            "Active Status Notification Error"
                        )
                else:
                    print(f"Skipped active status notification for external import: {self.name}")
        
        elif self.status == "Removed":
            # Send removal confirmation email to customer (only if not external import)
            if not self.is_external:
                try:
                    self.send_removal_confirmation_email()
                    print(f"Removal confirmation notification processed for client tradeline {self.name}")
                except Exception as e:
                    frappe.log_error(
                        f"Failed to send removal confirmation notification for client tradeline {self.name}: {str(e)}", 
                        "Removal Confirmation Notification Error"
                    )
            else:
                print(f"Skipped removal confirmation notification for external import: {self.name}")
    
    def recalculate_tradeline_remaining_spots(self):
        """
        Recalculate remaining spots for the attached tradeline
        by summing all active client tradelines and subtracting from max spots
        """
        if not self.tradeline:
            return
        
        try:
            # Get the tradeline document
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get sum of quantities from all active and inactive client tradelines for this tradeline
            active_client_tradelines = frappe.get_all("Client Tradelines",
                filters={
                    "tradeline": self.tradeline,
                    # "name": ["!=", self.name],
                    "status": ["in", ["Active", "Inactive", "Pending AU", "Refund Requested"]]
                },
                fields=["quantity"]
            )
            # Calculate total purchased spots
            total_purchased_spots = sum(int(ct.quantity or 0) for ct in active_client_tradelines)
            
            # Calculate remaining spots
            max_spots = int(tradeline_doc.max_spots or 0)
            new_remaining_spots = max_spots - total_purchased_spots
            
            # Ensure remaining spots doesn't go below 0
            new_remaining_spots = max(0, new_remaining_spots)
            
            if new_remaining_spots < 0:
                frappe.throw("Error: Remaining spots cannot be negative total purchased "+ str(new_remaining_spots))

            # Update the tradeline document only if values have changed
            if (tradeline_doc.purchased_spots != total_purchased_spots or 
                tradeline_doc.remaining_spots != new_remaining_spots):
                
                # Update fields without triggering hooks to avoid recursion
                frappe.db.set_value("Tradeline", self.tradeline, "purchased_spots", total_purchased_spots)
                frappe.db.set_value("Tradeline", self.tradeline, "remaining_spots", new_remaining_spots)
                
                # Add a comment to the tradeline about the update
                frappe.get_doc("Tradeline", self.tradeline).add_comment(
                    "Info", 
                    f"Spots recalculated: Purchased={total_purchased_spots}, Remaining={new_remaining_spots} "
                    f"(triggered by Client Tradeline {self.name} status change to '{self.status}')"
                )
                
                frappe.logger().info(
                    f"Updated Tradeline {self.tradeline}: "
                    f"purchased_spots={total_purchased_spots}, remaining_spots={new_remaining_spots}"
                )
                
        except Exception as e:
            frappe.throw(
                f"Error recalculating remaining spots for tradeline {self.tradeline} "
                f"from client tradeline {self.name}: {str(e)}", 
                "Tradeline Spots Recalculation Error"
            )
    
    def recalculate_tradeline_remaining_spots_by_tradeline(self, tradeline_name):
        """
        Recalculate remaining spots for a specific tradeline
        Used when deleting client tradelines
        """
        if not tradeline_name:
            return
        
        try:
            # Get the tradeline document
            tradeline_doc = frappe.get_doc("Tradeline", tradeline_name)
            
            # Get sum of quantities from all active client tradelines for this tradeline
            active_client_tradelines = frappe.get_all("Client Tradelines",
                filters={
                    "tradeline": tradeline_name,
                    "status": "Active"
                },
                fields=["quantity"]
            )
            
            # Calculate total purchased spots
            total_purchased_spots = sum(int(ct.quantity or 0) for ct in active_client_tradelines)
            
            # Calculate remaining spots
            max_spots = int(tradeline_doc.max_spots or 0)
            new_remaining_spots = max_spots - total_purchased_spots
            
            # Ensure remaining spots doesn't go below 0
            new_remaining_spots = max(0, new_remaining_spots)
            
            # Update the tradeline document
            frappe.db.set_value("Tradeline", tradeline_name, "purchased_spots", total_purchased_spots)
            frappe.db.set_value("Tradeline", tradeline_name, "remaining_spots", new_remaining_spots)
            
            # Add a comment to the tradeline about the update
            frappe.get_doc("Tradeline", tradeline_name).add_comment(
                "Info", 
                f"Spots recalculated after client tradeline deletion: "
                f"Purchased={total_purchased_spots}, Remaining={new_remaining_spots}"
            )
            
            frappe.logger().info(
                f"Updated Tradeline {tradeline_name} after deletion: "
                f"purchased_spots={total_purchased_spots}, remaining_spots={new_remaining_spots}"
            )
            
        except Exception as e:
            frappe.log_error(
                f"Error recalculating remaining spots for tradeline {tradeline_name} "
                f"after client tradeline deletion: {str(e)}", 
                "Tradeline Spots Recalculation Error"
            )
    
    def get_cart_details(self):
        """Get associated cart details"""
        if self.cart:
            return frappe.get_doc("Tradeline Cart", self.cart)
        return None
    
    def get_payment_request_details(self):
        """Get associated payment request details"""
        if self.payment_request:
            return frappe.get_doc("Payment Request", self.payment_request)
        return None
    
    def get_tradeline_details(self):
        """Get associated tradeline details"""
        if self.tradeline:
            return frappe.get_doc("Tradeline", self.tradeline)
        return None
    
    def send_au_assignment_email(self):
        """
        Send AU assignment notification email to the cardholder
        This method gathers all required data and sends the email using the AU Assignment template
        """
        try:
            # Get the tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get the cardholder (who receives the email)
            cardholder_doc = frappe.get_doc("Customer", tradeline_doc.card_holder)
            
            # Get the AU customer details (who is being added)
            au_customer_doc = frappe.get_doc("Customer", self.customer)
            
            # Get bank information
            bank_doc = frappe.get_doc("Tradeline Bank", tradeline_doc.bank) if tradeline_doc.bank else None
            
            # Get cardholder's first name
            cardholder_full_name = cardholder_doc.customer_name or ""
            cardholder_first_name = cardholder_full_name.split()[0] if cardholder_full_name else "Valued Customer"
            
            # Get AU customer details
            au_full_name = au_customer_doc.customer_name or ""
            au_name_parts = au_full_name.split()
            au_first_name = au_name_parts[0] if au_name_parts else "Customer"
            au_last_initial = au_name_parts[-1][0] if len(au_name_parts) > 1 else "X"
            
            # Get AU customer date of birth (MM/DD format)
            au_dob = "MM/DD"  # Default if no DOB available
            user_dob = frappe.db.get_value("User", au_customer_doc.email_id, "birth_date")
            if user_dob:
                from frappe.utils import formatdate
                au_dob = formatdate(user_dob, "MM/dd")

            # Get AU SSN last 4 digits
            au_ssn_last_4 = "XXXX"  # Default masked value
            if hasattr(au_customer_doc, 'tax_id') and au_customer_doc.tax_id:
                au_ssn_last_4 = str(au_customer_doc.tax_id)[-4:] if len(str(au_customer_doc.tax_id)) >= 4 else "XXXX"
            
            # Year opened is stored directly on the tradeline (age_year field is labeled "Year")
            year_opened = tradeline_doc.age_year or ""
            
            # closing_date is the day-of-month the statement closes; combine with the
            # current month/year (clamped to the last valid day of the month) to format MM/DD
            closing_date = "MM/DD"
            if tradeline_doc.closing_date:
                import calendar
                from datetime import date
                today = date.today()
                last_day = calendar.monthrange(today.year, today.month)[1]
                day = min(int(tradeline_doc.closing_date), last_day)
                closing_date = date(today.year, today.month, day).strftime("%m/%d")
            
            # Calculate payment amount (unit price for this client tradeline)
            payment_amount = f"{float(self.unit_price or 0):.2f}"
            
            # Prepare context for the email template
            context = {
                'cardholder_first_name': cardholder_first_name,
                'au_first_name': au_first_name,
                'au_last_initial': au_last_initial,
                'au_dob': au_dob,
                'au_ssn_last_4': au_ssn_last_4,
                'year_opened': year_opened,
                'bank_name': bank_doc.bank_name if bank_doc else tradeline_doc.bank,
                'credit_limit': f"{float(tradeline_doc.credit_limit or 0):,.0f}",
                'closing_date': closing_date,
                'payment_amount': payment_amount,
                'cardholder_login_link': 'https://www.rockettradeline.com/seller/purchased-tradelines'
            }
            
            # Send the email using the template
            from rockettradeline.utils.email_templates import send_email_from_template
            
            result = send_email_from_template(
                template_name='AU Assignment Notification',
                recipients=[cardholder_doc.email_id],
                context=context
            )
            
            if result.get('success'):
                # Add a comment to the client tradeline about the email sent
                self.add_comment(
                    "Info", 
                    f"AU assignment notification email sent to cardholder {cardholder_doc.email_id} "
                    f"for AU {au_first_name} {au_last_initial}."
                )
                frappe.logger().info(
                    f"AU assignment email sent successfully to {cardholder_doc.email_id} "
                    f"for client tradeline {self.name}"
                )
                return True
            else:
                frappe.log_error(
                    f"Failed to send AU assignment email to {cardholder_doc.email_id} "
                    f"for client tradeline {self.name}: {result.get('error')}", 
                    "AU Assignment Email Error"
                )
                return False
                
        except Exception as e:
            frappe.log_error(
                f"Error sending AU assignment email for client tradeline {self.name}: {str(e)}", 
                "AU Assignment Email Error"
            )
            return False

    def send_au_assignment_reminder_email(self):
        """
        Send AU assignment reminder email to the cardholder
        This method gathers all required data and sends the email using the AU Assignment Reminder template
        """
        try:
            # Get the tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get the cardholder (who receives the email)
            cardholder_doc = frappe.get_doc("Customer", tradeline_doc.card_holder)
            
            # Get the AU customer details (who is being added)
            au_customer_doc = frappe.get_doc("Customer", self.customer)
            
            # Get bank information
            bank_doc = frappe.get_doc("Tradeline Bank", tradeline_doc.bank) if tradeline_doc.bank else None
            
            # Get cardholder's first name
            cardholder_full_name = cardholder_doc.customer_name or ""
            cardholder_first_name = cardholder_full_name.split()[0] if cardholder_full_name else "Valued Customer"
            
            # Get AU customer details
            au_full_name = au_customer_doc.customer_name or ""
            au_name_parts = au_full_name.split()
            au_first_name = au_name_parts[0] if au_name_parts else "Customer"
            au_last_initial = au_name_parts[-1][0] if len(au_name_parts) > 1 else "X"
            
            # Get AU customer date of birth (MM/DD format)
            au_dob = "MM/DD"  # Default if no DOB available
            user_dob = frappe.db.get_value("User", au_customer_doc.email_id, "birth_date")
            if user_dob:
                from frappe.utils import formatdate
                au_dob = formatdate(user_dob, "MM/dd")

            # Get AU SSN last 4 digits
            au_ssn_last_4 = "XXXX"  # Default masked value
            if hasattr(au_customer_doc, 'tax_id') and au_customer_doc.tax_id:
                au_ssn_last_4 = str(au_customer_doc.tax_id)[-4:] if len(str(au_customer_doc.tax_id)) >= 4 else "XXXX"
            
            # Year opened is stored directly on the tradeline (age_year field is labeled "Year")
            year_opened = tradeline_doc.age_year or ""
            
            # closing_date is the day-of-month the statement closes; combine with the
            # current month/year (clamped to the last valid day of the month) to format MM/DD
            closing_date = "MM/DD"
            if tradeline_doc.closing_date:
                import calendar
                from datetime import date
                today = date.today()
                last_day = calendar.monthrange(today.year, today.month)[1]
                day = min(int(tradeline_doc.closing_date), last_day)
                closing_date = date(today.year, today.month, day).strftime("%m/%d")
            
            # Calculate payment amount (unit price for this client tradeline)
            payment_amount = f"{float(self.unit_price or 0):.2f}"
            
            # Prepare context for the email template
            context = {
                'cardholder_first_name': cardholder_first_name,
                'au_first_name': au_first_name,
                'au_last_initial': au_last_initial,
                'au_dob': au_dob,
                'au_ssn_last_4': au_ssn_last_4,
                'year_opened': year_opened,
                'bank_name': bank_doc.bank_name if bank_doc else tradeline_doc.bank,
                'credit_limit': f"{float(tradeline_doc.credit_limit or 0):,.0f}",
                'closing_date': closing_date,
                'payment_amount': payment_amount,
                'cardholder_login_link': 'https://www.rockettradeline.com/seller/purchased-tradelines'
            }
            
            # Send the email using the reminder template
            from rockettradeline.utils.email_templates import send_email_from_template
            
            result = send_email_from_template(
                template_name='AU Assignment Reminder',
                recipients=[cardholder_doc.email_id],
                context=context
            )
            
            if result.get('success'):
                # Add a comment to the client tradeline about the email sent
                self.add_comment(
                    "Info", 
                    f"AU assignment reminder email sent to cardholder {cardholder_doc.email_id} "
                    f"for AU {au_first_name} {au_last_initial}."
                )
                frappe.logger().info(
                    f"AU assignment reminder email sent successfully to {cardholder_doc.email_id} "
                    f"for client tradeline {self.name}"
                )
                return True
            else:
                frappe.log_error(
                    f"Failed to send AU assignment reminder email to {cardholder_doc.email_id} "
                    f"for client tradeline {self.name}: {result.get('error')}", 
                    "AU Assignment Reminder Email Error"
                )
                return False
                
        except Exception as e:
            frappe.log_error(
                f"Error sending AU assignment reminder email for client tradeline {self.name}: {str(e)}", 
                "AU Assignment Reminder Email Error"
            )
            return False

    def send_refund_request_notification_email(self):
        """
        Send refund request notification email to admin
        This method gathers all required data and sends the email using the Refund Request template
        """
        try:
            # Get the tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get the customer details (who is requesting refund)
            customer_doc = frappe.get_doc("Customer", self.customer)
            
            # Get bank information
            bank_doc = frappe.get_doc("Tradeline Bank", tradeline_doc.bank) if tradeline_doc.bank else None
            
            # Calculate tradeline age for display
            age_display = f"{tradeline_doc.age_year or 0} years"
            if tradeline_doc.age_month:
                age_display += f", {tradeline_doc.age_month} months"
            
            # Format dates
            request_date = frappe.utils.now()
            purchase_date = self.created_date or self.creation
            completion_date = self.completion_date or "N/A"
            expiry_date = self.expiry_date or "N/A"
            last_modified = self.modified
            
            # Get requesting user (could be admin or customer)
            requesting_user = frappe.session.user
            try:
                requesting_user_doc = frappe.get_doc("User", requesting_user)
                requesting_user_name = requesting_user_doc.full_name or requesting_user
            except:
                requesting_user_name = requesting_user
            
            # Format phone number
            customer_phone = getattr(customer_doc, 'mobile_no', None) or getattr(customer_doc, 'phone', None) or "N/A"
            
            # Prepare context for the email template
            context = {
                'client_tradeline_id': self.name,
                'request_date': str(request_date),
                'requesting_user': requesting_user_name,
                'previous_status': self._doc_before_save.status if hasattr(self, '_doc_before_save') else "Unknown",
                'refund_reason': self.refund_reason or "No specific reason provided",
                'customer_id': self.customer,
                'customer_name': customer_doc.customer_name or "N/A",
                'customer_email': customer_doc.email_id or "N/A",
                'customer_phone': customer_phone,
                'tradeline_id': self.tradeline,
                'tradeline_name': self.tradeline_name,
                'bank_name': bank_doc.bank_name if bank_doc else tradeline_doc.bank,
                'credit_limit': f"{float(tradeline_doc.credit_limit or 0):,.0f}",
                'tradeline_age': age_display,
                'quantity': str(self.quantity or 1),
                'unit_price': f"{float(self.unit_price or 0):.2f}",
                'total_amount': f"{float(self.total_amount or 0):.2f}",
                'payment_request_id': self.payment_request or "N/A",
                'cart_id': self.cart or "N/A",
                'purchase_date': str(purchase_date),
                'completion_date': str(completion_date),
                'expiry_date': str(expiry_date),
                'last_modified': str(last_modified),
                'refund_username': self.refund_username or "N/A",
                'refund_security_question': self.refund_security_question or "N/A",
                'refund_security_answer': self.refund_security_answer or "N/A",
                'refund_pin': self.refund_pin or "N/A",
                'refund_link': self.refund_link or "N/A"
            }
            
            # Send the email using the template
            from rockettradeline.utils.email_templates import send_email_from_template
            
            result = send_email_from_template(
                template_name='Refund Request Notification',
                recipients=["info@rockettradeline.com"],
                context=context
            )
            
            if result.get('success'):
                # Add a comment to the client tradeline about the email sent
                self.add_comment(
                    "Info", 
                    f"Refund request notification email sent to admin for customer {customer_doc.customer_name} "
                    f"({customer_doc.email_id}). Reason: {self.refund_reason or 'No reason provided'}"
                )
                frappe.logger().info(
                    f"Refund request notification email sent successfully for client tradeline {self.name}"
                )
                return True
            else:
                frappe.log_error(
                    f"Failed to send refund request notification email for client tradeline {self.name}: {result.get('error')}", 
                    "Refund Request Email Error"
                )
                return False
                
        except Exception as e:
            frappe.log_error(
                f"Error sending refund request notification email for client tradeline {self.name}: {str(e)}", 
                "Refund Request Email Error"
            )
            return False

    def send_active_status_notification_email(self):
        """
        Send active status notification email to customer
        This method gathers all required data and sends the email using the Active Status template
        """
        try:
            # Get the tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get the customer details (who receives the email)
            customer_doc = frappe.get_doc("Customer", self.customer)
            
            # Get bank information
            bank_doc = frappe.get_doc("Tradeline Bank", tradeline_doc.bank) if tradeline_doc.bank else None
            
            # Calculate year opened from tradeline age
            from datetime import datetime
            current_year = datetime.now().year
            year_opened = tradeline_doc.age_year 
            
            # Format closing date (day only)
            closing_day = "25th"  # Default
            if tradeline_doc.closing_date:
                from frappe.utils import formatdate
                day = int(tradeline_doc.closing_date)
                if day == 1:
                    closing_day = "1st"
                elif day == 2:
                    closing_day = "2nd"
                elif day == 3:
                    closing_day = "3rd"
                else:
                    closing_day = f"{day}th"
            
            # Get customer name parts
            customer_full_name = customer_doc.customer_name or "Customer"
            customer_name_parts = customer_full_name.split()
            customer_first_name = customer_name_parts[0] if customer_name_parts else "Customer"
            customer_last_name = customer_name_parts[-1] if len(customer_name_parts) > 1 else ""
            
            # Get mailing address from tradeline
            mailing_address = ""
            if tradeline_doc.mailing_address:
                address_doc = frappe.get_doc("Address", tradeline_doc.mailing_address)
                address_parts = []
                if address_doc.address_line1:
                    address_parts.append(address_doc.address_line1)
                if address_doc.city:
                    address_parts.append(address_doc.city)
                if address_doc.state:
                    address_parts.append(address_doc.state)
                if address_doc.pincode:
                    address_parts.append(address_doc.pincode)
                mailing_address = ", ".join(address_parts)
            
            # Format credit limit in K format
            credit_limit_k = f"${float(tradeline_doc.credit_limit or 0)/1000:.1f}K" if tradeline_doc.credit_limit else "$0K"
            
            # Prepare context for the email template
            context = {
                'customer_name': customer_full_name,
                'customer_first_name': customer_first_name,
                'customer_last_name': customer_last_name,
                'au_name': customer_full_name,  # Same as customer for AU name
                'year_opened': str(year_opened),
                'bank_name': bank_doc.bank_name if bank_doc else tradeline_doc.bank,
                'credit_limit_k': credit_limit_k,
                'closing_day': closing_day,
                'tradeline_info': f"{year_opened}, {bank_doc.bank_name if bank_doc else tradeline_doc.bank}, {credit_limit_k}, {closing_day}",
                'mailing_address': mailing_address
            }
            
            # Send the email using the template
            from rockettradeline.utils.email_templates import send_email_from_template
            recipient = customer_doc.account_manager or customer_doc.email_id

            result = send_email_from_template(
                template_name='Active Status Notification',
                recipients=[recipient],
                context=context
            )
            
            if result.get('success'):
                # Add a comment to the client tradeline about the email sent
                self.add_comment(
                    "Info", 
                    f"Active status notification email sent to customer {customer_doc.customer_name} "
                    f"({customer_doc.email_id}) for tradeline activation."
                )
                print(
                    f"Active status notification email sent successfully to {customer_doc.email_id} "
                    f"for client tradeline {self.name}"
                )
                return True
            else:
                frappe.log_error(
                    f"Failed to send active status notification email to {customer_doc.email_id} "
                    f"for client tradeline {self.name}: {result.get('error')}", 
                    "Active Status Email Error"
                )
                return False
                
        except Exception as e:
            frappe.log_error(
                f"Error sending active status notification email for client tradeline {self.name}: {str(e)}", 
                "Active Status Email Error"
            )
            return False

    def send_removal_confirmation_email(self):
        """
        Send removal confirmation email to customer
        This method gathers all required data and sends the email using the Removal Confirmation template
        """
        try:
            # Get the tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get the customer details (who receives the email)
            customer_doc = frappe.get_doc("Customer", self.customer)
            
            # Get bank information
            bank_doc = frappe.get_doc("Tradeline Bank", tradeline_doc.bank) if tradeline_doc.bank else None
            
            # Year opened is stored directly on the tradeline (age_year field is labeled "Year")
            year_opened = tradeline_doc.age_year or ""
            
            # Get customer name
            customer_full_name = customer_doc.customer_name or "Customer"
            
            # Format credit limit
            credit_limit_formatted = f"${float(tradeline_doc.credit_limit or 0):,.0f}" if tradeline_doc.credit_limit else "$0"
            
            # Prepare context for the email template
            context = {
                'customer_name': customer_full_name,
                'au_name': customer_full_name,  # Same as customer for AU name
                'bank_name': bank_doc.bank_name if bank_doc else tradeline_doc.bank,
                'year_opened': str(year_opened),
                'credit_limit': credit_limit_formatted,
                'tradeline_info': f"{bank_doc.bank_name if bank_doc else tradeline_doc.bank} {year_opened} {credit_limit_formatted}"
            }
            
            # Send the email using the template
            from rockettradeline.utils.email_templates import send_email_from_template
            
            result = send_email_from_template(
                template_name='Removal Confirmation',
                recipients=[customer_doc.email_id],
                context=context
            )
            
            if result.get('success'):
                # Add a comment to the client tradeline about the email sent
                self.add_comment(
                    "Info", 
                    f"Removal confirmation email sent to customer {customer_doc.customer_name} "
                    f"({customer_doc.email_id}) for tradeline removal confirmation."
                )
                print(
                    f"Removal confirmation email sent successfully to {customer_doc.email_id} "
                    f"for client tradeline {self.name}"
                )
                return True
            else:
                frappe.log_error(
                    f"Failed to send removal confirmation email to {customer_doc.email_id} "
                    f"for client tradeline {self.name}: {result.get('error')}", 
                    "Removal Confirmation Email Error"
                )
                return False
                
        except Exception as e:
            frappe.log_error(
                f"Error sending removal confirmation email for client tradeline {self.name}: {str(e)}", 
                "Removal Confirmation Email Error"
            )
            return False

    def send_non_posting_resolution_email(self):
        """
        Send Non-Posting Assistance Resolution email to customer
        This method is triggered when status changes from "Refund Requested" to "Active"
        """
        try:
            # Get the tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", self.tradeline)
            
            # Get the customer details (who receives the email)
            customer_doc = frappe.get_doc("Customer", self.customer)
            
            # Get bank information
            bank_doc = frappe.get_doc("Tradeline Bank", tradeline_doc.bank) if tradeline_doc.bank else None
            
            # Calculate tradeline age for display
            age_display = f"{tradeline_doc.age_year or 0} years"
            if tradeline_doc.age_month:
                age_display += f", {tradeline_doc.age_month} months"
            
            # Get current date/time for resolved date
            from frappe.utils import now_datetime, formatdate
            resolved_date = now_datetime()
            
            # Prepare context for the email template
            context = {
                'full_name': customer_doc.customer_name or "Customer",
                'client_tradeline_id': self.name,
                'resolved_date': str(resolved_date),
                'resolution_type': 'Status Change from Refund Requested to Active',
                'resolution_notes': f"The tradeline has been successfully reactivated and is now showing as Active. Previous refund request has been resolved.",
                'customer_email': customer_doc.email_id or "N/A",
                'tradeline_id': self.tradeline,
                'tradeline_name': self.tradeline_name,
                'bank_name': bank_doc.bank_name if bank_doc else tradeline_doc.bank,
                'credit_limit': f"{float(tradeline_doc.credit_limit or 0):,.0f}",
                'tradeline_age': age_display,
                'final_status': 'Active',
                'final_notes': 'Your tradeline is now active and posting to your credit report. You can monitor its status in your account dashboard.'
            }
            
            # Send the email using the template
            from rockettradeline.utils.email_templates import send_email_from_template
            
            result = send_email_from_template(
                template_name='Non-Posting Assistance Resolution',
                recipients=[customer_doc.email_id],
                context=context
            )
            
            if result.get('success'):
                # Add a comment to the client tradeline about the email sent
                self.add_comment(
                    "Info", 
                    f"Non-Posting Assistance Resolution email sent to customer {customer_doc.customer_name} "
                    f"({customer_doc.email_id}) after status change from Refund Requested to Active."
                )
                print(
                    f"Non-Posting Assistance Resolution email sent successfully to {customer_doc.email_id} "
                    f"for client tradeline {self.name}"
                )
                return True
            else:
                frappe.log_error(
                    f"Failed to send Non-Posting Assistance Resolution email to {customer_doc.email_id} "
                    f"for client tradeline {self.name}: {result.get('error')}", 
                    "Non-Posting Resolution Email Error"
                )
                return False
                
        except Exception as e:
            frappe.log_error(
                f"Error sending Non-Posting Assistance Resolution email for client tradeline {self.name}: {str(e)}", 
                "Non-Posting Resolution Email Error"
            )
            return False


def create_client_tradelines_from_payment(payment_request_doc):
    """
    Create Client Tradelines records from completed payment request
    This function is called from the Payment Request hook
    """
    try:
        # Get the cart associated with the payment request
        cart = frappe.get_doc("Tradeline Cart", payment_request_doc.cart_id)
        
        # Get customer from cart
        customer = cart.customer
        customer_name = ""
        if customer:
            customer_doc = frappe.get_doc("Customer", customer)
            customer_name = customer_doc.customer_name
        
        # Loop through cart items and create Client Tradelines for each
        created_records = []
        
        for cart_item in cart.items:
            # Get tradeline details
            tradeline_doc = frappe.get_doc("Tradeline", cart_item.tradeline)
            
            # Create Client Tradelines record
            client_tradeline = frappe.get_doc({
                "doctype": "Client Tradelines",
                "customer": customer,
                "customer_name": customer_name,
                "cart": payment_request_doc.cart_id,
                "payment_request": payment_request_doc.name,
                "tradeline": cart_item.tradeline,
                "tradeline_name": f"{tradeline_doc.bank} - ${tradeline_doc.credit_limit}",
                "quantity": cart_item.quantity,
                "unit_price": cart_item.rate,
                "total_amount": cart_item.amount,
                "status": "Pending AU",
                "created_date": now_datetime(),
                "notes": f"Created from payment request {payment_request_doc.name}"
            })
            
            client_tradeline.insert(ignore_permissions=True)
            created_records.append(client_tradeline.name)
            
            frappe.logger().info(f"Created Client Tradeline: {client_tradeline.name}")
        
        # Log successful creation
        frappe.logger().info(f"Created {len(created_records)} Client Tradelines records for payment {payment_request_doc.name}")
        
        # Add comment to payment request
        payment_request_doc.add_comment(
            "Comment", 
            f"Created {len(created_records)} Client Tradelines records: {', '.join(created_records)}"
        )
        
        return created_records
        
    except Exception as e:
        frappe.log_error(f"Error creating Client Tradelines from payment {payment_request_doc.name}: {str(e)}", "Client Tradelines Creation Error")
        raise e


def test_send_verification_email_simple():
    doc = frappe.get_doc("Client Tradelines","CT-00000084" )
    doc.send_active_status_notification_email()