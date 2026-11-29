import {
  ChartNoAxesCombined,
  ClipboardList,
  Headset,
  LayoutDashboard,
  Package,
  RotateCcw,
  ScanLine,
  Settings2,
  ShoppingBasket,
  Tags,
  Trash2,
  Truck,
  Users,
  Warehouse,
  type LucideIcon,
} from 'lucide-react'

export type UserRole = 'owner' | 'manager' | 'cashier' | 'inventory_manager'

export const roleLabels: Record<UserRole, string> = {
  owner: 'Shop owner',
  manager: 'Manager',
  cashier: 'Cashier',
  inventory_manager: 'Inventory manager',
}

export interface NavigationItem {
  label: string
  href: string
  icon: LucideIcon
  roles: UserRole[]
  description: string
}

export interface NavigationGroup {
  label: string
  items: NavigationItem[]
}

export const navigationGroups: NavigationGroup[] = [
  {
    label: 'Workspace',
    items: [
      {
        label: 'Dashboard',
        href: '/dashboard',
        icon: LayoutDashboard,
        roles: ['owner', 'manager', 'cashier', 'inventory_manager'],
        description: 'Store overview',
      },
    ],
  },
  {
    label: 'Catalogue',
    items: [
      {
        label: 'Products',
        href: '/dashboard/products',
        icon: Package,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Product catalogue',
      },
      {
        label: 'Categories',
        href: '/dashboard/categories',
        icon: Tags,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Product categories',
      },
      {
        label: 'Suppliers',
        href: '/dashboard/suppliers',
        icon: Truck,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Supplier directory',
      },
    ],
  },
  {
    label: 'Store operations',
    items: [
      {
        label: 'Inventory',
        href: '/dashboard/inventory',
        icon: Warehouse,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Stock and adjustments',
      },
      {
        label: 'Purchases',
        href: '/dashboard/purchases',
        icon: ShoppingBasket,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Goods received',
      },
      {
        label: 'Point of sale',
        href: '/dashboard/pos',
        icon: ScanLine,
        roles: ['owner', 'manager', 'cashier'],
        description: 'Checkout',
      },
      {
        label: 'Sales history',
        href: '/dashboard/sales-history',
        icon: ClipboardList,
        roles: ['owner', 'manager', 'cashier'],
        description: 'Past transactions',
      },
      {
        label: 'Returns',
        href: '/dashboard/returns',
        icon: RotateCcw,
        roles: ['owner', 'manager', 'cashier'],
        description: 'Returns and refunds',
      },
      {
        label: 'Wastage',
        href: '/dashboard/wastage',
        icon: Trash2,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Damaged and expired stock',
      },
    ],
  },
  {
    label: 'Insights',
    items: [
      {
        label: 'Reports',
        href: '/dashboard/reports',
        icon: ChartNoAxesCombined,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Sales and stock reports',
      },
      {
        label: 'AI assistant',
        href: '/dashboard/assistant',
        icon: Headset,
        roles: ['owner', 'manager', 'inventory_manager'],
        description: 'Business insights assistant',
      },
    ],
  },
  {
    label: 'Administration',
    items: [
      {
        label: 'User management',
        href: '/dashboard/users',
        icon: Users,
        roles: ['owner'],
        description: 'Team and access',
      },
      {
        label: 'Settings',
        href: '/dashboard/settings',
        icon: Settings2,
        roles: ['owner', 'manager'],
        description: 'Shop preferences',
      },
    ],
  },
]

export function getNavigationForRole(role: UserRole): NavigationGroup[] {
  return getNavigationForRoles([role])
}

export function getNavigationForRoles(roles: UserRole[]): NavigationGroup[] {
  const allowedRoles = new Set(roles)
  return navigationGroups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) =>
        item.roles.some((role) => allowedRoles.has(role)),
      ),
    }))
    .filter((group) => group.items.length > 0)
}

export function getNavigationItem(href: string): NavigationItem | undefined {
  return navigationGroups
    .flatMap((group) => group.items)
    .find((item) => item.href === href)
}
