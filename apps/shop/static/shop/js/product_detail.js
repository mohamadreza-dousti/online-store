    function changeProductImage(button) {
        const mainImage = document.getElementById("main-product-image");

        if (!mainImage) return;

        const thumbnailImage = button.querySelector("img");

        mainImage.src = thumbnailImage.src;
        mainImage.alt = thumbnailImage.alt;

        document
            .querySelectorAll(".product-thumbnails button")
            .forEach(item => item.classList.remove("selected"));

        button.classList.add("selected");
    }


    function selectProductColor(button) {
        document
            .querySelectorAll(".color-options .color-option")
            .forEach(item => item.classList.remove("selected"));

        button.classList.add("selected");

        document.getElementById("selected-color").value =
            button.dataset.colorId;
    }


    document
        .getElementById("add-to-cart-form")
        .addEventListener("submit", async function(event) {
            event.preventDefault();

            const form = this;
            const button = form.querySelector(".add-to-cart");
            const message = document.getElementById("cart-message");

            const colorInput = document.getElementById("selected-color");

            if (colorInput && !colorInput.value) {
                showCartMessage("لطفاً رنگ محصول را انتخاب کنید.", "error");
                return;
            }

            button.disabled = true;
            button.textContent = "در حال افزودن...";

            try {
                const response = await fetch(form.action, {
                    method: "POST",
                    body: new FormData(form),
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "افزودن محصول انجام نشد.");
                }

                showCartMessage(data.message, "success");

                const cartBadge = document.getElementById("cart-count");

                if (cartBadge) {
                    cartBadge.textContent = data.cart_count;
                    cartBadge.style.display =
                        data.cart_count > 0 ? "flex" : "none";
                }

            } catch (error) {
                showCartMessage(
                    error.message || "خطایی رخ داد. دوباره تلاش کنید.",
                    "error"
                );
            } finally {
                button.disabled = false;
                button.textContent = "افزودن به سبد خرید";
            }
        });


    function showCartMessage(text, type) {
        const message = document.getElementById("cart-message");

        message.textContent = text;
        message.className = "cart-message " + type;

        message.classList.add("show");

        clearTimeout(window.cartMessageTimer);

        window.cartMessageTimer = setTimeout(function() {
            message.classList.remove("show");
        }, 3000);
    }

    document.addEventListener("DOMContentLoaded", function () {

        const grid = document.getElementById("relatedProductsGrid");
        const toggleButton = document.getElementById("relatedProductsToggle");

        if (!grid || !toggleButton) return;

        toggleButton.addEventListener("click", function () {

            const isExpanded = grid.classList.toggle("show-all");

            toggleButton.textContent = isExpanded
                ? "نمایش کمتر"
                : "مشاهده محصولات بیشتر";

            toggleButton.setAttribute(
                "aria-expanded",
                isExpanded ? "true" : "false"
            );
        });
    });

    document.addEventListener("DOMContentLoaded", function () {

        const reviewList = document.getElementById("reviewList");
        const toggleButton = document.getElementById("reviewsToggle");

        if (!reviewList || !toggleButton) return;

        toggleButton.addEventListener("click", function () {

            const isExpanded = reviewList.classList.toggle("show-all");

            toggleButton.textContent = isExpanded
                ? "نمایش کمتر"
                : "مشاهده نظرات بیشتر";

            toggleButton.setAttribute(
                "aria-expanded",
                isExpanded ? "true" : "false"
            );

        });

    });