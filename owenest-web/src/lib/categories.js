import { Bus, House, PartyPopper, Plane, Receipt, ShoppingCart, Sofa, UtensilsCrossed, Zap } from '@lucide/vue'

export const categories = [
  { value: 'rent', label: 'Kira', icon: House },
  { value: 'bill', label: 'Fatura', icon: Zap },
  { value: 'grocery', label: 'Market', icon: ShoppingCart },
  { value: 'food', label: 'Yemek', icon: UtensilsCrossed },
  { value: 'transport', label: 'Ulaşım', icon: Bus },
  { value: 'home', label: 'Ev eşyası', icon: Sofa },
  { value: 'fun', label: 'Eğlence', icon: PartyPopper },
  { value: 'travel', label: 'Seyahat', icon: Plane },
  { value: 'other', label: 'Diğer', icon: Receipt },
]

export const categoryMap = Object.fromEntries(categories.map((c) => [c.value, c]))
