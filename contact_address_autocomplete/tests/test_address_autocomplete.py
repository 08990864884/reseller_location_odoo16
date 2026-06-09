from odoo.tests.common import TransactionCase


class TestAddressAutocomplete(TransactionCase):

    def test_nominatim_result_mapping(self):
        indonesia = self.env.ref("base.id")
        east_java = self.env["res.country.state"].search(
            [("country_id", "=", indonesia.id), ("name", "ilike", "Jawa Timur")],
            limit=1,
        )
        result = {
            "lat": "-7.9881",
            "lon": "112.6258",
            "address": {
                "suburb": "Kasin",
                "city_district": "Klojen",
                "city": "Kota Malang",
                "state": "Jawa Timur",
                "postcode": "65117",
                "country_code": "id",
            },
        }

        values = self.env["res.partner"]._address_values_from_nominatim(
            result,
            source_street=(
                "Jl. Arif Margono No.5, Kasin, Kec. Klojen, "
                "Kota Malang, Jawa Timur 65117"
            ),
        )

        self.assertEqual(values["street2"], "Kasin, Klojen")
        self.assertEqual(values["address_district"], "Klojen")
        self.assertEqual(values["city"], "Kota Malang")
        self.assertEqual(values["zip"], "65117")
        self.assertEqual(values["country_id"], indonesia.id)
        if east_java:
            self.assertEqual(values["state_id"], east_java.id)
        self.assertEqual(values["partner_latitude"], -7.9881)
        self.assertEqual(values["address_geocode_accuracy"], "area")

    def test_search_query_fallback_removes_number_and_district(self):
        queries = self.env["res.partner"]._address_search_queries(
            "Jl. Arif Margono No.5, Kasin, Kec. Klojen, Kota Malang"
        )

        self.assertEqual(
            queries[-1], "Jalan Arif Margono, Kasin, Kota Malang"
        )

    def test_extract_google_maps_coordinates(self):
        partner_model = self.env["res.partner"]

        self.assertEqual(
            partner_model._extract_coordinates("-7.9851, 112.6247"),
            (-7.9851, 112.6247),
        )
        self.assertEqual(
            partner_model._extract_coordinates(
                "https://www.google.com/maps/@-7.9851,112.6247,20z"
            ),
            (-7.9851, 112.6247),
        )

    def test_precise_coordinates_are_not_overwritten(self):
        partner = self.env["res.partner"].create({"name": "Toko Presisi"})
        partner._set_precise_coordinates(
            -7.9851, 112.6247, source="manual"
        )

        self.assertEqual(partner.address_geocode_accuracy, "manual")
        self.assertAlmostEqual(partner.partner_latitude, -7.9851, places=7)

        partner.write({"street": "Alamat baru"})

        self.assertAlmostEqual(partner.partner_latitude, -7.9851, places=7)
        self.assertAlmostEqual(partner.partner_longitude, 112.6247, places=7)
