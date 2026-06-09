import logging
import re
import time
import unicodedata

import requests

from odoo import _, api, fields, models
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = "res.partner"

    address_village = fields.Char(string="Kelurahan/Desa")
    address_district = fields.Char(string="Kecamatan")
    address_geocode_accuracy = fields.Selection(
        [
            ("building", "Nomor Bangunan"),
            ("street", "Titik Jalan"),
            ("area", "Titik Wilayah"),
            ("manual", "Titik Toko Presisi (Pin)"),
            ("gps", "Titik Toko Presisi (GPS)"),
        ],
        string="Akurasi Koordinat",
        readonly=True,
    )
    address_location_input = fields.Char(
        string="Koordinat / Link Google Maps",
        help=(
            "Masukkan latitude,longitude atau link Google Maps yang mengandung "
            "koordinat, contoh: -7.985100,112.624700."
        ),
    )
    address_gps_accuracy = fields.Float(
        string="Akurasi GPS (meter)",
        readonly=True,
        digits=(10, 2),
    )
    auto_complete_address = fields.Boolean(
        string="Lengkapi Alamat Otomatis",
        default=True,
        help="Lengkapi wilayah dan koordinat ketika Street diubah pada form kontak.",
    )

    def write(self, values):
        address_fields = {"street", "street2", "zip", "city", "state_id", "country_id"}
        precise_partners = self.filtered(
            lambda partner: partner.address_geocode_accuracy in ("manual", "gps")
        )
        if (
            len(self) == 1
            and precise_partners
            and address_fields.intersection(values)
            and "partner_latitude" not in values
            and "partner_longitude" not in values
        ):
            values = dict(
                values,
                partner_latitude=self.partner_latitude,
                partner_longitude=self.partner_longitude,
            )
        return super().write(values)

    @api.onchange("street")
    def _onchange_street_auto_complete_address(self):
        for partner in self:
            if partner.auto_complete_address and partner.street:
                partner._complete_address_from_street(show_error=False)

    def action_complete_address_from_street(self):
        for partner in self:
            partner._complete_address_from_street(show_error=True)
        labels = dict(self._fields["address_geocode_accuracy"].selection)
        accuracy = labels.get(self.address_geocode_accuracy, _("Tidak diketahui"))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Alamat berhasil dilengkapi"),
                "message": _("Akurasi koordinat: %s") % accuracy,
                "type": "success",
                "sticky": self.address_geocode_accuracy != "building",
            },
        }

    def action_apply_store_pin(self):
        self.ensure_one()
        latitude, longitude = self._extract_coordinates(self.address_location_input)
        self._set_precise_coordinates(latitude, longitude, source="manual")
        return self._coordinate_notification()

    @api.model
    def set_store_gps_coordinates(self, partner_id, latitude, longitude, accuracy):
        partner = self.browse(partner_id).exists()
        if not partner:
            raise UserError(_("Kontak tidak ditemukan."))
        partner._set_precise_coordinates(
            latitude, longitude, source="gps", accuracy=accuracy
        )
        return True

    def _set_precise_coordinates(self, latitude, longitude, source, accuracy=0):
        self.ensure_one()
        try:
            latitude = float(latitude)
            longitude = float(longitude)
            accuracy = float(accuracy or 0)
        except (TypeError, ValueError):
            raise UserError(_("Format koordinat tidak valid."))
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise UserError(_("Koordinat berada di luar rentang yang valid."))
        self.write(
            {
                "partner_latitude": latitude,
                "partner_longitude": longitude,
                "address_geocode_accuracy": source,
                "address_gps_accuracy": max(accuracy, 0),
                "date_localization": fields.Date.context_today(self),
            }
        )

    @api.model
    def _extract_coordinates(self, value):
        if not value:
            raise UserError(_("Masukkan koordinat atau link Google Maps."))
        patterns = [
            r"^\s*(-?\d+(?:\.\d+)?)\s*[,;]\s*(-?\d+(?:\.\d+)?)\s*$",
            r"@(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)",
            r"[?&](?:q|query|destination)=(-?\d+(?:\.\d+)?)[,%2C]+(-?\d+(?:\.\d+)?)",
        ]
        for pattern in patterns:
            match = re.search(pattern, value, re.I)
            if match:
                return float(match.group(1)), float(match.group(2))
        raise UserError(
            _(
                "Koordinat tidak ditemukan. Gunakan format latitude,longitude "
                "atau link Google Maps lengkap yang memuat koordinat."
            )
        )

    def _coordinate_notification(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Titik toko tersimpan"),
                "message": _(
                    "Koordinat presisi: %(latitude).7f, %(longitude).7f",
                    latitude=self.partner_latitude,
                    longitude=self.partner_longitude,
                ),
                "type": "success",
                "sticky": False,
            },
        }

    def _complete_address_from_street(self, show_error=True):
        self.ensure_one()
        if not self.street:
            if show_error:
                raise UserError(_("Isi Street terlebih dahulu."))
            return False

        result = self._nominatim_search(self.street)
        if not result:
            if show_error:
                raise UserError(
                    _("Alamat tidak ditemukan. Periksa nama jalan, nomor, dan wilayah.")
                )
            return False

        values = self._address_values_from_nominatim(result, source_street=self.street)
        precise_location = self.address_geocode_accuracy in ("manual", "gps")
        for field_name, value in values.items():
            if precise_location and field_name in (
                "partner_latitude",
                "partner_longitude",
                "address_geocode_accuracy",
            ):
                continue
            if value and (
                field_name in ("partner_latitude", "partner_longitude")
                or not self[field_name]
            ):
                self[field_name] = value
        return True

    @api.model
    def _nominatim_search(self, street):
        url = "https://nominatim.openstreetmap.org/search"
        headers = {
            "User-Agent": "Odoo Contact Address Autocomplete/16.0",
            "Accept-Language": "id,en",
        }
        queries = self._address_search_queries(street)
        for index, query in enumerate(queries):
            if index:
                time.sleep(1)
            params = {
                "format": "jsonv2",
                "q": query,
                "addressdetails": 1,
                "limit": 1,
                "countrycodes": "id",
            }
            try:
                response = requests.get(
                    url, params=params, headers=headers, timeout=10
                )
                response.raise_for_status()
                results = response.json()
            except (requests.RequestException, ValueError):
                _logger.warning("Nominatim address lookup failed", exc_info=True)
                return False
            if results:
                return results[0]
        return False

    @api.model
    def _address_search_queries(self, street):
        normalized = re.sub(r"\bJl\.?\s*", "Jalan ", street, flags=re.I)
        normalized = re.sub(r"\bKec\.?\s*", "Kecamatan ", normalized, flags=re.I)
        relaxed = re.sub(r"\b(?:no\.?|nomor)\s*\d+[a-z]?\b", "", normalized, flags=re.I)
        relaxed = re.sub(r",?\s*Kecamatan\s+[^,]+", "", relaxed, flags=re.I)
        relaxed = re.sub(r"\s+,", ",", relaxed)
        relaxed = re.sub(r"\s{2,}", " ", relaxed)
        return list(dict.fromkeys([street.strip(), normalized.strip(), relaxed.strip(" ,")]))

    @api.model
    def _address_values_from_nominatim(self, result, source_street=None):
        address = result.get("address", {})
        parsed = self._parse_indonesian_address(source_street or "")
        village = self._first_address_value(
            address, "village", "suburb", "quarter", "neighbourhood", "hamlet"
        )
        district = self._first_address_value(
            address, "city_district", "district", "subdistrict"
        )
        city = self._first_address_value(
            address, "city", "town", "municipality", "regency", "county"
        )
        village = parsed.get("village") or village
        district = parsed.get("district") or district
        city = parsed.get("city") or city
        state_name = parsed.get("state") or self._first_address_value(
            address, "state", "region"
        )
        country = self.env["res.country"].search(
            [("code", "=", (address.get("country_code") or "id").upper())],
            limit=1,
        )
        state = self._find_country_state(state_name, country)

        street2_parts = []
        if village:
            street2_parts.append(village)
        if district and district not in street2_parts:
            street2_parts.append(district)

        values = {
            "street2": ", ".join(street2_parts),
            "address_village": village,
            "address_district": district,
            "city": city,
            "zip": parsed.get("zip") or address.get("postcode"),
            "country_id": country.id,
            "state_id": state.id,
            "address_geocode_accuracy": self._geocode_accuracy(result),
        }
        try:
            values.update(
                {
                    "partner_latitude": float(result["lat"]),
                    "partner_longitude": float(result["lon"]),
                    "date_localization": fields.Date.context_today(self),
                }
            )
        except (KeyError, TypeError, ValueError):
            pass
        return values

    @api.model
    def _parse_indonesian_address(self, street):
        parts = [part.strip() for part in street.split(",") if part.strip()]
        values = {}
        for index, part in enumerate(parts):
            district = re.match(r"^(?:kec\.?|kecamatan)\s+(.+)$", part, re.I)
            city = re.match(r"^((?:kota|kab\.?|kabupaten)\s+.+)$", part, re.I)
            postcode = re.search(r"\b(\d{5})\b", part)
            if district:
                values["district"] = district.group(1).strip()
                if index > 0 and not re.match(
                    r"^(?:jl\.?|jalan)\s+", parts[index - 1], re.I
                ):
                    values["village"] = parts[index - 1]
            elif city:
                values["city"] = city.group(1).strip()
            if postcode:
                values["zip"] = postcode.group(1)
                state = re.sub(r"\b\d{5}\b", "", part).strip()
                if state:
                    values["state"] = state
        if "state" not in values and values.get("city"):
            city_index = next(
                (
                    index
                    for index, part in enumerate(parts)
                    if part.lower() == values["city"].lower()
                ),
                -1,
            )
            if city_index >= 0 and city_index + 1 < len(parts):
                values["state"] = re.sub(
                    r"\b\d{5}\b", "", parts[city_index + 1]
                ).strip()
        return values

    @api.model
    def _geocode_accuracy(self, result):
        address = result.get("address", {})
        if address.get("house_number"):
            return "building"
        if address.get("road") or result.get("class") == "highway":
            return "street"
        return "area"

    @api.model
    def _find_country_state(self, state_name, country):
        if not state_name or not country:
            return self.env["res.country.state"]
        states = self.env["res.country.state"].search([("country_id", "=", country.id)])
        target = self._normalize_region_name(state_name)
        return next(
            (
                state
                for state in states
                if self._normalize_region_name(state.name) == target
            ),
            self.env["res.country.state"],
        )

    @api.model
    def _normalize_region_name(self, name):
        normalized = unicodedata.normalize("NFKD", name or "")
        normalized = normalized.encode("ascii", "ignore").decode()
        normalized = re.sub(
            r"\b(provinsi|province|daerah khusus|daerah istimewa)\b",
            "",
            normalized,
            flags=re.I,
        )
        return re.sub(r"[^a-z0-9]", "", normalized.lower())

    @api.model
    def _first_address_value(self, address, *keys):
        return next((address[key] for key in keys if address.get(key)), False)
