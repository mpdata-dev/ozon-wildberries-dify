# Privacy

The plugin sends requests over HTTPS to `api.mpdata.dev`, the API of MPData, a paid third-party service.
It sends your MPData API key as a Bearer credential on each request.
Saving a key requests the top level of the category list to check the key.

| Tool | Data sent to MPData |
| --- | --- |
| Product search | Marketplace, search query, category, brand and seller IDs, price range, order, number of products |
| Prices and stock, Product details | Marketplace and product IDs |
| Reviews | Marketplace, product ID, order, rating and text filters, number of reviews |
| Q&A | Marketplace, product ID, number of questions |
| Seller details | Marketplace and seller IDs |

The plugin does not collect or send any other user data. It does not store the API key, the inputs or the results, and does not log them.

The plugin returns to Dify what any buyer sees on the marketplace. This may include the public names of review and question authors and the public legal details of sellers.

MPData keeps the history of requests to its API, see the [MPData privacy policy](https://mpdata.dev/privacy/) (in Russian).
Dify may keep inputs and results in its own logs, see the [Dify privacy policy](https://dify.ai/privacy).

Questions: [support@mpdata.dev](mailto:support@mpdata.dev)
