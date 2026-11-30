import { ServicesWidget } from "@/visualizations/widgets/ServicesWidget";
import { LatestWidget } from "@/visualizations/widgets/LatestWidget";
import { AlertsWidget, CoverageWidget } from "@/visualizations/widgets/FeedWidgets";

/**
 * Dashboard visualization registry. To add a widget, create a component in ./widgets
 * and append an entry here. `span` is the number of columns (of 3) it occupies on large screens.
 */
export const DASHBOARD_WIDGETS = [
  { id: "services", component: ServicesWidget, span: 2 },
  { id: "coverage", component: CoverageWidget, span: 1 },
  { id: "latest", component: LatestWidget, span: 2 },
  { id: "alerts", component: AlertsWidget, span: 1 },
];
