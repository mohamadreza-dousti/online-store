
document.addEventListener("DOMContentLoaded", async () => {
    const provinceSelects = document.querySelectorAll(".province-select");

    try {
        const response = await fetch(
            "/static/account/data/iran-provinces-cities.json"
        );

        if (!response.ok) {
            throw new Error("دریافت اطلاعات استان‌ها ناموفق بود.");
        }

        const provinces = await response.json();

        provinceSelects.forEach((provinceSelect) => {
            const form = provinceSelect.closest("form");
            const citySelect = form.querySelector(".city-select");

            const selectedProvince = provinceSelect.dataset.selected || "";
            const selectedCity = citySelect.dataset.selected || "";

            provinces.forEach((item) => {
                const option = document.createElement("option");
                option.value = item.province;
                option.textContent = item.province;
                provinceSelect.appendChild(option);
            });

            function updateCities(province, selectedCity = "") {
                citySelect.innerHTML = "";

                const placeholder = document.createElement("option");
                placeholder.value = "";
                placeholder.textContent = province
                    ? "انتخاب شهر"
                    : "ابتدا استان را انتخاب کنید";

                citySelect.appendChild(placeholder);

                const provinceData = provinces.find(
                    (item) => item.province === province
                );

                if (!provinceData) {
                    citySelect.disabled = true;
                    return;
                }

                provinceData.cities.forEach((city) => {
                    const option = document.createElement("option");
                    option.value = city;
                    option.textContent = city;
                    citySelect.appendChild(option);
                });

                citySelect.disabled = false;

                if (
                    selectedCity &&
                    provinceData.cities.includes(selectedCity)
                ) {
                    citySelect.value = selectedCity;
                }
            }

            provinceSelect.addEventListener("change", () => {
                updateCities(provinceSelect.value);
            });

            if (selectedProvince) {
                provinceSelect.value = selectedProvince;
                updateCities(selectedProvince, selectedCity);
            }
        });
    } catch (error) {
        console.error("Address form error:", error);
    }
});