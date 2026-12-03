import {
  BookOpen,
  Briefcase,
  Bus,
  CirclePlus,
  Coins,
  Gift,
  GraduationCap,
  HeartPulse,
  House,
  Laptop,
  PartyPopper,
  Plane,
  Receipt,
  Repeat,
  RotateCcw,
  Shirt,
  ShoppingCart,
  Sofa,
  UtensilsCrossed,
  Zap,
} from '@lucide/vue'

export const expenseCategories = [
  { value: 'rent', label: 'Kira', icon: House },
  { value: 'bill', label: 'Fatura', icon: Zap },
  { value: 'grocery', label: 'Market', icon: ShoppingCart },
  { value: 'food', label: 'Yemek', icon: UtensilsCrossed },
  { value: 'transport', label: 'Ulaşım', icon: Bus },
  { value: 'health', label: 'Sağlık', icon: HeartPulse },
  { value: 'clothing', label: 'Giyim', icon: Shirt },
  { value: 'subscription', label: 'Abonelik', icon: Repeat },
  { value: 'education', label: 'Eğitim', icon: GraduationCap },
  { value: 'home', label: 'Ev eşyası', icon: Sofa },
  { value: 'tech', label: 'Teknoloji', icon: Laptop },
  { value: 'fun', label: 'Eğlence', icon: PartyPopper },
  { value: 'travel', label: 'Seyahat', icon: Plane },
  { value: 'other', label: 'Diğer', icon: Receipt },
]

export const incomeCategories = [
  { value: 'salary', label: 'Maaş', icon: Briefcase },
  { value: 'side', label: 'Ek gelir', icon: Coins },
  { value: 'scholarship', label: 'Burs', icon: BookOpen },
  { value: 'gift', label: 'Hediye', icon: Gift },
  { value: 'refund', label: 'Geri ödeme', icon: RotateCcw },
  { value: 'other_income', label: 'Diğer gelir', icon: CirclePlus },
]

export const ledgerCategory = Object.fromEntries([...expenseCategories, ...incomeCategories].map((c) => [c.value, c]))
