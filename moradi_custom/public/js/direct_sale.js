(() => {
	const DIRECT_SALE_MODE = "Direct Sale";
	const CREATE_GROUP = __("Create");
	const REFRESH_WRAPPED = Symbol.for("moradi_custom.direct_sale.refresh_wrapped");

	function apply_delivery_note_direct_sale_ui(frm) {
		if (frm.doc.custom_billing_mode !== DIRECT_SALE_MODE) {
			return;
		}

		frm.remove_custom_button(__("Sales Invoice"), CREATE_GROUP);
		frm.remove_custom_button(__("Credit Note"), CREATE_GROUP);
	}

	function apply_sales_order_direct_sale_ui(frm) {
		if (frm.doc.custom_billing_mode !== DIRECT_SALE_MODE) {
			return;
		}

		frm.remove_custom_button(__("Sales Invoice"), CREATE_GROUP);
	}

	function wrap_controller_refresh(Controller, apply_ui) {
		if (!Controller?.prototype || Controller.prototype[REFRESH_WRAPPED]) {
			return;
		}

		const prototype = Controller.prototype;
		const original_refresh = prototype.refresh;
		if (typeof original_refresh !== "function") {
			return;
		}

		Object.defineProperty(prototype, REFRESH_WRAPPED, { value: true });
		prototype.refresh = function (...args) {
			const result = original_refresh.apply(this, args);
			if (typeof result?.then === "function") {
				return result.then((value) => {
					apply_ui(this.frm);
					return value;
				});
			}

			apply_ui(this.frm);
			return result;
		};
	}

	wrap_controller_refresh(
		erpnext.stock?.DeliveryNoteController,
		apply_delivery_note_direct_sale_ui
	);
	wrap_controller_refresh(
		erpnext.selling?.SalesOrderController,
		apply_sales_order_direct_sale_ui
	);
})();
