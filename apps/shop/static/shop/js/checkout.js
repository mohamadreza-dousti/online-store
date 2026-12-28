document.addEventListener("DOMContentLoaded", function () {
    const savedScrollY = sessionStorage.getItem("checkoutScrollY");

    if (savedScrollY !== null) {
        window.scrollTo(0, Number(savedScrollY));
        sessionStorage.removeItem("checkoutScrollY");
    }
});