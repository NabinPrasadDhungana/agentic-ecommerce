import React from "react";
import { useLocation, useSearchParams } from "react-router-dom";

//Methods
import { getProductList } from "../../services/Product";

//Components
import ProductCard from "../../components/ui/cards/ProductCard/ProductCard";
import { Button, Menu, MenuItem } from "@mui/material";

const FIT_OPTIONS = ["Slim", "Regular", "Relaxed"];
const COLOR_OPTIONS = [
  "Black",
  "White",
  "Blue",
  "Green",
  "Red",
  "Grey",
  "Brown",
  "Navy",
];
const PRICE_OPTIONS = [
  { label: "Price: Low to High", value: "price_asc" },
  { label: "Price: High to Low", value: "price_desc" },
];

type MenuKind = "fit" | "color" | "price";

export default function Products() {
  const [products, setProducts] = React.useState<any>();
  const [loading, setLoading] = React.useState<boolean>(true);
  const { search } = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const [anchorEl, setAnchorEl] = React.useState<HTMLElement | null>(null);
  const [openMenu, setOpenMenu] = React.useState<MenuKind | null>(null);

  // The URL is the single source of truth, so the in-page filters compose
  // with the nav links (/products?category=Tops&color=Blue&sort=price_asc)
  const fit = searchParams.get("fit");
  const color = searchParams.get("color");
  const sort = searchParams.get("sort");

  React.useEffect(() => {
    const fetchProducts = async () => {
      setLoading(true);
      // Nav links set the filter as a query string, e.g. /products?category=Tops
      const params = new URLSearchParams(search);
      const response = await getProductList({
        page: 0,
        limit: 50,
        category: params.get("category") ?? undefined,
        type: params.get("type") ?? undefined,
        sale: params.get("sale") === "true",
        sort: params.get("sort") ?? undefined,
        color: params.get("color") ?? undefined,
        fit: params.get("fit") ?? undefined,
      });
      setProducts(response);
      setLoading(false);
    };

    fetchProducts();
  }, [search]);

  const openMenuFor =
    (menu: MenuKind) => (event: React.MouseEvent<HTMLButtonElement>) => {
      setAnchorEl(event.currentTarget);
      setOpenMenu(menu);
    };

  const closeMenu = () => {
    setAnchorEl(null);
    setOpenMenu(null);
  };

  const setParam = (key: string, value: string | null) => {
    const next = new URLSearchParams(search);
    if (value === null) {
      next.delete(key);
    } else {
      next.set(key, value);
    }
    setSearchParams(next);
    closeMenu();
  };

  let priceLabel = "Price";
  if (sort === "price_asc") priceLabel = "Price: Low to High";
  else if (sort === "price_desc") priceLabel = "Price: High to Low";

  return (
    <main>
      <section id="filters">
        <Button
          variant={fit ? "contained" : "outlined"}
          onClick={openMenuFor("fit")}
        >
          {fit ? `Fit: ${fit}` : "Fit"}
        </Button>
        <Button
          variant={color ? "contained" : "outlined"}
          onClick={openMenuFor("color")}
        >
          {color ? `Color: ${color}` : "Color"}
        </Button>
        <Button
          variant={sort?.startsWith("price") ? "contained" : "outlined"}
          onClick={openMenuFor("price")}
        >
          {priceLabel}
        </Button>
        <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={closeMenu}>
          {openMenu === "fit" && [
            <MenuItem
              key="any"
              selected={fit === null}
              onClick={() => setParam("fit", null)}
            >
              Any fit
            </MenuItem>,
            ...FIT_OPTIONS.map((option) => (
              <MenuItem
                key={option}
                selected={fit === option}
                onClick={() => setParam("fit", option)}
              >
                {option}
              </MenuItem>
            )),
          ]}
          {openMenu === "color" && [
            <MenuItem
              key="any"
              selected={color === null}
              onClick={() => setParam("color", null)}
            >
              Any color
            </MenuItem>,
            ...COLOR_OPTIONS.map((option) => (
              <MenuItem
                key={option}
                selected={color === option}
                onClick={() => setParam("color", option)}
              >
                {option}
              </MenuItem>
            )),
          ]}
          {openMenu === "price" && [
            <MenuItem
              key="any"
              selected={sort === null}
              onClick={() => setParam("sort", null)}
            >
              Default order
            </MenuItem>,
            ...PRICE_OPTIONS.map((option) => (
              <MenuItem
                key={option.value}
                selected={sort === option.value}
                onClick={() => setParam("sort", option.value)}
              >
                {option.label}
              </MenuItem>
            )),
          ]}
        </Menu>
      </section>
      <section
        id="product-info"
        className="flex flex-wrap gap-[3rem] justify-evenly"
      >
        {loading ? (
          <div>Loading...</div>
        ) : (
          <>
            {products ? (
              <>
                {
                  //@ts-ignore
                  products.map((product, i) => (
                    <ProductCard key={product.id ?? i} product={product} />
                  ))
                }
              </>
            ) : (
              <div>Error retrieving products...</div>
            )}
          </>
        )}
      </section>
    </main>
  );
}
