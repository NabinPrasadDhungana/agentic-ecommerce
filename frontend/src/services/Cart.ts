import { BACKEND_URL } from "../constants";
import { ICartItem } from "../types/CartTypes";

export interface ICartPrice {
  subtotal: number;
  tax: number;
  total: number;
  item_count: number;
}

/** Mirrors CartBase returned by GET/POST/PUT/DELETE /cart */
export interface ICartResponse {
  id: number;
  user_id: string;
  items: ICartItem[];
  subtotal: number;
  total: number;
}

export interface ICheckoutResult {
  order_id: number;
  item_count: number;
  total: number;
}

/** Thrown for any non-2xx response so callers can show the API's message. */
export class CartError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

const authHeaders = (): HeadersInit => {
  const token = localStorage.getItem("accessToken");
  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
};

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BACKEND_URL}${path}`, { ...init, headers: authHeaders() });
  } catch {
    throw new CartError(0, "Could not reach the server");
  }

  if (res.status === 401) {
    // Token missing or expired — send the user back to login
    localStorage.removeItem("accessToken");
    window.location.assign("/login");
    throw new CartError(401, "Please log in to use your cart");
  }

  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new CartError(res.status, body?.detail || "Something went wrong");
  }
  return body as T;
}

export const getCart = () => request<ICartResponse>("/cart").then((c) => c.items);

export const addToCart = (product_id: number, size_id: number, quantity: number) =>
  request<ICartResponse>("/cart", {
    method: "POST",
    body: JSON.stringify({ product_id, size_id, quantity }),
  }).then((c) => c.items);

export const updateCartItem = (cart_item_id: number, quantity: number) =>
  request<ICartResponse>(`/cart/${cart_item_id}`, {
    method: "PUT",
    body: JSON.stringify({ quantity }),
  }).then((c) => c.items);

export const removeCartItem = (cart_item_id: number) =>
  request<ICartResponse>(`/cart/${cart_item_id}`, { method: "DELETE" }).then((c) => c.items);

export const getCartPrice = () => request<ICartPrice>("/cart/price");

export const checkout = () =>
  request<ICheckoutResult>("/checkout", { method: "POST" });
