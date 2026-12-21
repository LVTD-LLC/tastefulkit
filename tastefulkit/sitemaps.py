from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import sitemaps
from django.urls import reverse

from apps.pages.blog import published_posts
from apps.pages.views import get_docs_navigation, get_flat_page_list


def public_site_url():
    return settings.SITE_URL.rstrip("/")


class ConfiguredSite:
    """Sitemap site object backed by SITE_URL instead of django_site defaults."""

    def __init__(self):
        parsed_url = urlsplit(public_site_url())
        self.domain = parsed_url.netloc
        self.name = self.domain


def configured_sitemap_protocol():
    parsed_url = urlsplit(public_site_url())
    return parsed_url.scheme or "https"


class ConfiguredSitemapMixin:
    """Render sitemap URLs from SITE_URL, not the mutable django_site row."""

    def get_urls(self, page=1, site=None, protocol=None):
        return super().get_urls(
            page=page,
            site=ConfiguredSite(),
            protocol=configured_sitemap_protocol(),
        )


class StaticViewSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    """Generate Sitemap for the site"""

    priority = 0.9

    def items(self):
        """Identify items that will be in the Sitemap

        Returns:
            List: urlNames that will be in the Sitemap
        """
        return [
            "landing",
            "how_to_use",
            "blog_index",
            "tools_index",
            "reference_brief",
            "ui_libraries",
            "ai_skills",
            "design_md_examples",
            "login_page_examples",
            "website_footer_examples",
            "uses",
            "privacy_policy",
            "terms_of_service",
        ]

    def location(self, item):
        """Get location for each item in the Sitemap

        Args:
            item (str): Item from the items function

        Returns:
            str: Url for the sitemap item
        """
        return reverse(item)


class DocumentationSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    def items(self):
        return [page["url"] for page in get_flat_page_list(get_docs_navigation())]

    def location(self, item):
        return item


class BlogSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    def items(self):
        return published_posts()

    def location(self, item):
        return item.url

    def lastmod(self, item):
        return item.updated


class UILibrarySitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    def items(self):
        from apps.catalogue.libraries import visible_libraries

        return visible_libraries()

    def lastmod(self, item):
        return item.updated_at


class FlowSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    def items(self):
        from apps.catalogue.flows import published_flows

        paths = [reverse("product_flow", args=[flow.pk]) for flow, _ in published_flows()]
        return [reverse("product_flows"), *paths] if paths else []

    def location(self, item):
        return item


class ReferenceSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    def items(self):
        from apps.catalogue.discovery import INDEXABLE
        from apps.catalogue.services import visible_designs

        return visible_designs().filter(INDEXABLE).order_by("id").only("id", "kind", "updated_at")

    def lastmod(self, item):
        return item.updated_at


class AISkillSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    def items(self):
        from apps.catalogue.skills import skill_results

        return skill_results()

    def lastmod(self, item):
        return item.updated_at


sitemaps = {
    "references": ReferenceSitemap,
    "flows": FlowSitemap,
    "ai_skills": AISkillSitemap,
    "ui_libraries": UILibrarySitemap,
    "static": StaticViewSitemap,
    "docs": DocumentationSitemap,
    "blog": BlogSitemap,
}
