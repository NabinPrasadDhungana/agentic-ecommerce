import { Dispatch, SetStateAction } from "react";

// Mirrors CartItemBase returned by the cart API
export interface ICartItem {
  id: number;
  product_id: number;
  slug: string;
  product_name: string;
  image_url: string | null;
  size_id: number;
  size: string;
  quantity: number;
  price: number;
  line_total: number;
  stock_quantity: number;
}

export interface ICartContext {
  cart: ICartItem[];
  setCart: Dispatch<SetStateAction<ICartItem[]>>;
}
