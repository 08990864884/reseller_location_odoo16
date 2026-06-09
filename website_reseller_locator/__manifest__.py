{
    "name": "Website Reseller Locator",
    "version": "16.0.1.0.0",
    "category": "Website/Website",
    "author": "Abdurrachman Basurroh",
    "summary": "Cari reseller terdekat berdasarkan lokasi pengunjung website",
    "license": "LGPL-3",
    "depends": ["website", "base_geolocalize", "contact_address_autocomplete"],
    "data": [
        "views/res_partner_views.xml",
        "views/website_reseller_templates.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "website_reseller_locator/static/src/scss/reseller_locator.scss",
            "website_reseller_locator/static/src/js/reseller_locator.js",
        ],
    },
    "installable": True,
    "application": True,
}
