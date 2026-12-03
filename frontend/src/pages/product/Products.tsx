import React from "react";
import { useLocation } from "react-router-dom";

//Methods
import { getProductList } from "../../services/Product";

//Components
import ProductCard from "../../components/ui/cards/ProductCard/ProductCard";
import { Typography } from "@mui/material";
import { Button } from "@mui/material";
export default function Products() {
  const [products, setProducts] = React.useState<any>();
  const [loading, setLoading] = React.useState<boolean>(true);
  const { search } = useLocation();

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
      });
      setProducts(response);
      setLoading(false);
    };

    fetchProducts();
  }, [search]);
  return (
    <main>
      <section id="filters">
        <Button variant="outlined">Fit</Button>
        <Button variant="outlined">Color</Button>
        <Button variant="outlined">Price</Button>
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
                    <ProductCard product={product} />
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
