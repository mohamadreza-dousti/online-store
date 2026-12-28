
document.addEventListener("DOMContentLoaded", function () {

    const cartProducts = document.querySelector(".cart-products");

    if (!cartProducts) return;

    function getCookie(name) {
        const cookies = document.cookie.split(";");

        for (let cookie of cookies) {
            cookie = cookie.trim();

            if (cookie.startsWith(name + "=")) {
                return decodeURIComponent(cookie.substring(name.length + 1));
            }
        }

        return null;
    }

    function formatPrice(value) {
        return Number(value).toLocaleString("en-US");
    }

    async function sendRequest(url, data = {}) {
        const response = await fetch(url, {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded",
                "X-CSRFToken": getCookie("csrftoken"),
                "X-Requested-With": "XMLHttpRequest"
            },
            body: new URLSearchParams(data)
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "خطایی رخ داد.");
        }

        return result;
    }

    function updateCartSummary(data) {
        const quantityElement = document.getElementById("cart-total-quantity");
        const subtotalElement = document.getElementById("cart-subtotal");
        const cartCountElement = document.getElementById("cart-count");

        if (quantityElement && data.total_quantity !== undefined) {
            quantityElement.textContent =
                formatPrice(data.total_quantity) + " عدد";
        }

        if (subtotalElement && data.subtotal !== undefined) {
            subtotalElement.textContent =
                formatPrice(data.subtotal) + " تومان";
        }

        if (cartCountElement && data.cart_count !== undefined) {
            cartCountElement.textContent = data.cart_count;
            cartCountElement.style.display =
                data.cart_count > 0 ? "" : "none";
        }
    }

    cartProducts.addEventListener("click", async function (event) {

        const increaseButton = event.target.closest(".increase");
        const decreaseButton = event.target.closest(".decrease");
        const removeButton = event.target.closest(".remove-product");

        const button = increaseButton || decreaseButton || removeButton;

        if (!button) return;

        const productActions = button.closest(".product-actions");

        if (!productActions) return;

        const updateUrl = productActions.dataset.updateUrl;
        const removeUrl = productActions.dataset.removeUrl;

        if (button.disabled) return;

        button.disabled = true;

        try {

            if (removeButton) {

                const confirmed = confirm("آیا از حذف این محصول اطمینان دارید؟");

                if (!confirmed) return;

                await sendRequest(removeUrl);

                location.reload();
                return;
            }

            const quantityElement =
                productActions.querySelector(".quantity-value");

            let quantity = parseInt(quantityElement.textContent);

            if (increaseButton) quantity++;
            if (decreaseButton) quantity--;

            if (quantity < 1 || quantity > 99) return;

            const result = await sendRequest(updateUrl, {
                quantity: quantity
            });

            quantityElement.textContent = result.quantity;

            const product = productActions.closest(".selected-product");

            const lineTotal = product.querySelector(".line-total");

            if (lineTotal) {
                lineTotal.textContent =
                    formatPrice(result.line_total) + " تومان";
            }

            const decrease =
                productActions.querySelector(".decrease");

            const increase =
                productActions.querySelector(".increase");

            decrease.disabled = result.quantity <= 1;
            increase.disabled = result.quantity >= 99;

            updateCartSummary(result);

        } catch (error) {

            alert(error.message);

        } finally {

            button.disabled = false;

        }

    });

});
