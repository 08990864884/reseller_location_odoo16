/** @odoo-module **/

import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

async function captureStoreGps(env, action) {
    const partnerId = action.context.active_id;
    const notification = env.services.notification;

    if (!partnerId) {
        notification.add(_t("Simpan kontak terlebih dahulu."), {
            type: "warning",
        });
        return;
    }
    if (!navigator.geolocation) {
        notification.add(_t("Perangkat ini tidak mendukung GPS browser."), {
            type: "danger",
        });
        return;
    }

    notification.add(
        _t("Mencari GPS presisi. Tetap berada di depan toko..."),
        { type: "info" }
    );

    const position = await new Promise((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(resolve, reject, {
            enableHighAccuracy: true,
            timeout: 30000,
            maximumAge: 0,
        });
    }).catch((error) => {
        const messages = {
            1: _t("Izin lokasi ditolak. Aktifkan izin lokasi browser."),
            2: _t("Sinyal GPS tidak tersedia."),
            3: _t("Pencarian GPS melewati batas waktu."),
        };
        notification.add(messages[error.code] || _t("GPS gagal dibaca."), {
            type: "danger",
            sticky: true,
        });
        return null;
    });

    if (!position) {
        return;
    }

    const { latitude, longitude, accuracy } = position.coords;
    await env.services.orm.call(
        "res.partner",
        "set_store_gps_coordinates",
        [partnerId, latitude, longitude, accuracy]
    );
    notification.add(
        _t(`Titik toko tersimpan. Akurasi GPS sekitar ${accuracy.toFixed(1)} meter.`),
        { type: accuracy <= 20 ? "success" : "warning", sticky: accuracy > 20 }
    );
    await env.services.action.doAction({
        type: "ir.actions.act_window",
        res_model: "res.partner",
        res_id: partnerId,
        views: [[false, "form"]],
        target: "current",
    });
}

registry
    .category("actions")
    .add("contact_address_autocomplete.capture_store_gps", captureStoreGps);
