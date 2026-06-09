import math

from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_reseller = fields.Boolean(
        string="Reseller",
        help="Reseller aktif akan dapat ditemukan melalui halaman pencarian reseller.",
    )
    reseller_whatsapp = fields.Char(
        string="WhatsApp Reseller",
        help="Nomor WhatsApp publik, gunakan format kode negara, contoh 628123456789.",
    )
    reseller_public_note = fields.Text(
        string="Informasi Publik Reseller",
        help="Informasi singkat yang boleh ditampilkan kepada pengunjung website.",
    )

    @api.model
    def _haversine_distance(self, latitude, longitude, partner):
        earth_radius_km = 6371.0088
        lat1 = math.radians(latitude)
        lat2 = math.radians(partner.partner_latitude)
        delta_lat = lat2 - lat1
        delta_lon = math.radians(partner.partner_longitude - longitude)
        value = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        )
        return earth_radius_km * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))

    @api.model
    def get_nearest_resellers(self, latitude, longitude, limit=5):
        resellers = self.search(
            [
                ("is_reseller", "=", True),
                ("active", "=", True),
                ("partner_latitude", "!=", 0),
                ("partner_longitude", "!=", 0),
            ]
        )
        ranked = [
            {
                "partner": partner,
                "distance_km": self._haversine_distance(
                    latitude, longitude, partner
                ),
            }
            for partner in resellers
        ]
        return sorted(ranked, key=lambda item: item["distance_km"])[:limit]
