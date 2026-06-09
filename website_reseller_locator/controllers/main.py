from werkzeug.exceptions import BadRequest

from odoo import http
from odoo.http import request


class WebsiteResellerLocator(http.Controller):

    @http.route("/reseller", type="http", auth="public", website=True, sitemap=True)
    def reseller_locator(self, **kwargs):
        return request.render("website_reseller_locator.reseller_locator_page")

    @http.route(
        "/reseller/nearest",
        type="json",
        auth="public",
        website=True,
        methods=["POST"],
    )
    def nearest_reseller(self, latitude=None, longitude=None, limit=5):
        try:
            latitude = float(latitude)
            longitude = float(longitude)
            limit = min(max(int(limit), 1), 5)
        except (TypeError, ValueError):
            raise BadRequest("Koordinat lokasi tidak valid.")

        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise BadRequest("Koordinat lokasi berada di luar rentang yang valid.")

        resellers = request.env["res.partner"].sudo().get_nearest_resellers(
            latitude, longitude, limit=limit
        )
        return {
            "resellers": [
                {
                    "id": reseller["partner"].id,
                    "name": reseller["partner"].display_name,
                    "address": reseller["partner"].contact_address or "",
                    "phone": reseller["partner"].phone
                    or reseller["partner"].mobile
                    or "",
                    "whatsapp": reseller["partner"].reseller_whatsapp or "",
                    "google_maps_url": reseller["partner"].address_location_input
                    or "",
                    "note": reseller["partner"].reseller_public_note or "",
                    "latitude": reseller["partner"].partner_latitude,
                    "longitude": reseller["partner"].partner_longitude,
                    "distance_km": round(reseller["distance_km"], 2),
                }
                for reseller in resellers
            ]
        }
