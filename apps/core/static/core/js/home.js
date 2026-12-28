
document.addEventListener("DOMContentLoaded", function () {

    const button = document.getElementById("toggleCategories");
    const categoriesSection = document.querySelector(".categories");

    if (!button) return;

    button.addEventListener("click", function () {

        const categories = document.querySelectorAll(".extra-category");

        const expanded = button.classList.toggle("expanded");

        categories.forEach(function (category) {
            category.classList.toggle("show", expanded);
        });

        button.innerHTML = expanded
            ? 'نمایش کمتر <i class="fa-solid fa-chevron-up"></i>'
            : 'مشاهده همه <i class="fa-solid fa-chevron-down"></i>';

        // اسکرول به ابتدای دسته بندی ها هنگام جمع کردن
        if (!expanded && categoriesSection) {
            categoriesSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }

    });

});