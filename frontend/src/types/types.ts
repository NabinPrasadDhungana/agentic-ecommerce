export interface IProductSize {
  size_id: number;
  size: string;
  stock_quantity: number;
}

export interface IProduct {
  id: number;
  slug: string;
  product_type: string;
  product_name: string;
  price: number;
  sale_price: number | null;
  blurb: string;
  description?: string;
  image_url: string;
  sizes?: IProductSize[];
}

export class Product implements IProduct {
  id: number;
  slug: string;
  product_type: string;
  product_name: string;
  sale_price: number | null;
  price: number;
  blurb: string;
  description?: string;
  image_url: string;
  sizes: IProductSize[];

  constructor(product: IProduct) {
    this.id = product.id;
    this.slug = product.slug;
    this.product_type = product.product_type;
    this.product_name = product.product_name;
    this.price = product.price;
    this.sale_price = product.sale_price;
    this.blurb = product.blurb;
    this.description = product.description;
    this.image_url = product.image_url;
    // The list endpoint omits sizes, so default to an empty array
    this.sizes = product.sizes ?? [];
  }

  /** Price the customer actually pays, preferring the sale price. */
  get effectivePrice(): number {
    return this.sale_price ?? this.price;
  }

  get inStock(): boolean {
    return this.sizes.some((s) => s.stock_quantity > 0);
  }
}

export interface IOrderItem {
  id: number;
  order_id: number;
  product_id: number;
  quantity: number;
}

export interface IOrder {
  id: number;
  user_id: number;
  created_at: Date;
  items: IOrderItem[];
}

export interface IReview {
  id: number;
  product_id: number;
  author_id: number;
  content: string;
  rating: number;
}

export interface IUser {
  id: number;
  username: string;
  email: string;
  is_active?: boolean; // Optional
}

export default {};
