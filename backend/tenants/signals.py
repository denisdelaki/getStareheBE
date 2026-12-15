"""Cache invalidation signal receivers for Domain and Tenant mutations."""

import logging

from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from tenants.models import Domain, Tenant

logger = logging.getLogger("starehe.tenants")

DOMAIN_CACHE_PREFIX = "starehe:domain:"
TENANT_KEY_CACHE_PREFIX = "starehe:tenant_key:"


@receiver([post_save, post_delete], sender=Domain)
def invalidate_domain_cache(sender: type[Domain], instance: Domain, **kwargs: object) -> None:
    """Invalidates cached domain mapping when domain is updated or deleted."""
    cache_key = f"{DOMAIN_CACHE_PREFIX}{instance.host.lower()}"
    try:
        cache.delete(cache_key)
    except Exception as exc:
        logger.debug("Could not invalidate domain cache for %s: %s", cache_key, exc)


@receiver(post_save, sender=Tenant)
def invalidate_tenant_domains_cache(
    sender: type[Tenant], instance: Tenant, **kwargs: object
) -> None:
    """Invalidates all cached domains and tenant-ID lookups when tenant changes."""
    for domain in instance.domains.all():
        cache_key = f"{DOMAIN_CACHE_PREFIX}{domain.host.lower()}"
        try:
            cache.delete(cache_key)
        except Exception as exc:
            logger.debug("Could not invalidate tenant domain cache for %s: %s", cache_key, exc)
    for key in (str(instance.id).lower(), instance.slug.lower()):
        try:
            cache.delete(f"{TENANT_KEY_CACHE_PREFIX}{key}")
        except Exception as exc:
            logger.debug("Could not invalidate tenant key cache for %s: %s", key, exc)
