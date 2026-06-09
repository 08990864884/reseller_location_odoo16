{
    "name": "Contact Address Autocomplete Indonesia",
    "version": "16.0.1.0.0",
    "category": "Contacts",
    "author": "Abdurrachman Basurroh",
    "summary": "Lengkapi alamat dan koordinat kontak dari Street",
    "license": "LGPL-3",
    "depends": ["contacts", "base_geolocalize"],
    "data": [
        "views/res_partner_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "contact_address_autocomplete/static/src/js/store_gps_action.js",
        ],
    },
    "installable": True,
    "application": True,
}
