    document.getElementById("categories").addEventListener("change", function () {
        const category = this.value;
        const url = new URL(window.location.href);

        if (category === "all") {
            url.searchParams.delete("category");
        } else {
            url.searchParams.set("category", category);
        }

        url.searchParams.delete("page");

        window.location.href = url.toString();
    });