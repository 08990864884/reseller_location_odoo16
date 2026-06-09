odoo.define("website_reseller_locator.locator", function (require) {
    "use strict";

    const ajax = require("web.ajax");
    const publicWidget = require("web.public.widget");

    publicWidget.registry.ResellerLocator = publicWidget.Widget.extend({
        selector: ".o_reseller_locator",
        events: {
            "click .js_find_nearest_reseller": "_onFindNearest",
        },

        async _onFindNearest(event) {
            event.preventDefault();
            const button = event.currentTarget;

            if (!navigator.geolocation) {
                this._showError("Browser Anda tidak mendukung akses lokasi.");
                return;
            }

            button.disabled = true;
            this._setStatus("Meminta akses lokasi...", "info");

            navigator.geolocation.getCurrentPosition(
                (position) => this._findReseller(position, button),
                (error) => this._handleLocationError(error, button),
                {
                    enableHighAccuracy: true,
                    timeout: 15000,
                    maximumAge: 60000,
                }
            );
        },

        async _findReseller(position, button) {
            this._setStatus("Mencari reseller terdekat...", "info");
            try {
                const result = await ajax.jsonRpc("/reseller/nearest", "call", {
                    latitude: position.coords.latitude,
                    longitude: position.coords.longitude,
                    limit: 5,
                });
                if (!result.resellers.length) {
                    this._showError(
                        "Belum ada reseller aktif yang memiliki koordinat lokasi."
                    );
                    return;
                }

                this._showResellers(result.resellers);
                this._setStatus(
                    `${result.resellers.length} reseller terdekat ditemukan. Pilih arah navigasi atau chat reseller.`,
                    "success"
                );
            } catch (error) {
                this._showError("Pencarian gagal. Silakan coba kembali.");
            } finally {
                button.disabled = false;
            }
        },

        _showResellers(resellers) {
            const content = this.el.querySelector(".o_reseller_result_content");
            const results = this.el.querySelector(".o_reseller_results");
            content.textContent = "";

            for (const reseller of resellers) {
                content.append(this._resellerCard(reseller));
            }
            results.classList.remove("d-none");
        },

        _resellerCard(reseller) {
            const column = document.createElement("div");
            column.className = "col-12";

            const card = document.createElement("article");
            card.className = "card o_reseller_card border-0 shadow-sm h-100";

            const body = document.createElement("div");
            body.className = "card-body p-4";

            const name = document.createElement("h3");
            name.className = "h5 mb-2";
            name.textContent = reseller.name;

            const address = document.createElement("p");
            address.className = "text-muted mb-2";
            address.textContent = reseller.address || "Alamat belum dicantumkan";

            const distance = document.createElement("p");
            distance.className = "fw-bold text-primary mb-2";
            distance.textContent = `Jarak garis lurus sekitar ${reseller.distance_km} km`;

            body.append(name, address, distance);

            if (reseller.note) {
                const note = document.createElement("p");
                note.className = "mb-3";
                note.textContent = reseller.note;
                body.append(note);
            }

            const actions = document.createElement("div");
            actions.className = "d-flex flex-wrap gap-2 mt-3";

            const directions = document.createElement("a");
            directions.className = "btn btn-primary";
            directions.href = this._directionsUrl(reseller);
            directions.target = "_blank";
            directions.rel = "noopener noreferrer";
            directions.innerHTML = '<i class="fa fa-map-marker me-2"></i>Arahkan';
            actions.append(directions);

            const chatUrl = this._whatsappUrl(reseller);
            if (chatUrl) {
                const chat = document.createElement("a");
                chat.className = "btn btn-success";
                chat.href = chatUrl;
                chat.target = "_blank";
                chat.rel = "noopener noreferrer";
                chat.innerHTML = '<i class="fa fa-whatsapp me-2"></i>Chat Reseller';
                actions.append(chat);
            }

            body.append(actions);
            card.append(body);
            column.append(card);
            return column;
        },

        _directionsUrl(reseller) {
            if (/^https?:\/\//i.test(reseller.google_maps_url || "")) {
                return reseller.google_maps_url;
            }
            const destination = encodeURIComponent(
                `${reseller.latitude},${reseller.longitude}`
            );
            return `https://www.google.com/maps/dir/?api=1&destination=${destination}`;
        },

        _whatsappUrl(reseller) {
            let number = (reseller.whatsapp || "").replace(/\D/g, "");
            if (number.startsWith("0")) {
                number = `62${number.slice(1)}`;
            }
            if (!number) {
                return "";
            }
            const message = encodeURIComponent(
                `Halo ${reseller.name}, saya menemukan kontak Anda melalui pencarian reseller terdekat.`
            );
            return `https://wa.me/${number}?text=${message}`;
        },

        _handleLocationError(error, button) {
            const messages = {
                1: "Akses lokasi ditolak. Izinkan lokasi pada browser lalu coba lagi.",
                2: "Lokasi Anda tidak dapat ditemukan.",
                3: "Pencarian lokasi terlalu lama. Silakan coba lagi.",
            };
            this._showError(messages[error.code] || "Gagal membaca lokasi Anda.");
            button.disabled = false;
        },

        _showError(message) {
            this._setStatus(message, "danger");
        },

        _setStatus(message, type) {
            const status = this.el.querySelector(".o_reseller_status");
            status.className = `o_reseller_status alert alert-${type} mt-4`;
            status.textContent = message;
        },
    });
});
