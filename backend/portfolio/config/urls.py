from rest_framework.routers import DefaultRouter

from .views import PortfolioViewSet, SectionViewSet

router = DefaultRouter()
router.register('portfolios', PortfolioViewSet, basename='portfolio')
router.register('sections', SectionViewSet, basename='section')

urlpatterns = router.urls
