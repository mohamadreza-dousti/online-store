from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return [
            "core:home",
            "core:about",
            "core:contact",
            "core:terms",
            "shop:shop",
        ]

    def location(self, item):
        return reverse(item)