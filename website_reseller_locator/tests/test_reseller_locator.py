from odoo.tests.common import TransactionCase


class TestResellerLocator(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env["res.partner"].search([("is_reseller", "=", True)]).write(
            {"is_reseller": False}
        )

    def test_nearest_reseller_order(self):
        partner_model = self.env["res.partner"]
        near = partner_model.create(
            {
                "name": "Reseller Dekat",
                "is_reseller": True,
                "partner_latitude": -6.2000,
                "partner_longitude": 106.8166,
            }
        )
        partner_model.create(
            {
                "name": "Reseller Jauh",
                "is_reseller": True,
                "partner_latitude": -7.2504,
                "partner_longitude": 112.7688,
            }
        )

        result = partner_model.get_nearest_resellers(
            -6.2088, 106.8456, limit=1
        )

        self.assertEqual(result[0]["partner"], near)
        self.assertLess(result[0]["distance_km"], 5)

    def test_nearest_reseller_returns_at_most_five(self):
        partner_model = self.env["res.partner"]
        for index in range(6):
            partner_model.create(
                {
                    "name": "Reseller %s" % index,
                    "is_reseller": True,
                    "partner_latitude": -6.20 - (index * 0.01),
                    "partner_longitude": 106.81,
                }
            )

        result = partner_model.get_nearest_resellers(-6.20, 106.81, limit=5)

        self.assertEqual(len(result), 5)
        self.assertEqual(result[0]["partner"].name, "Reseller 0")
