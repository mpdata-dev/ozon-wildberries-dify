# Privacy

The plugin sends requests over HTTPS to `api.mpdata.dev`, the API of MPData, a paid third-party service.
It sends your MPData API key as a Bearer credential on each request.
Saving a key requests the top level of the category list to check the key.

| Tool | Data sent to MPData |
| --- | --- |
| Product search | Marketplace, search query, category, brand and seller IDs, price range and whether only products inside it are needed, order, number of products |
| Prices and stock, Product details | Marketplace and product IDs |
| Reviews | Marketplace, product ID, order, highest rating, whether only reviews with text, whether only reviews of this variant, whether seller replies are needed, number of reviews |
| Q&A | Marketplace, product ID, number of questions |
| Seller details | Marketplace and seller IDs |

If you enter a link to a product, the plugin takes the ID out of it and sends only the ID.

Like any HTTPS request, each one also shows MPData the IP address of the server that runs the plugin. The `User-Agent` header has the name and version of the `mpdata` Python package.

The plugin does not collect or send any other user data. It does not store the API key, the inputs or the results, and does not log them.

The plugin returns to Dify what any buyer sees on the marketplace. This may include the public names of review and question authors and the public legal details of sellers.

MPData collects account data (email, name and ID), IP addresses and the history of requests to its API. It uses them to run, protect and improve the service, does not sell them, and passes them to third parties only if the law requires it, if the service needs it (for example billing, email and analytics services), or with your consent. To have your account and its data deleted, write to [support@mpdata.dev](mailto:support@mpdata.dev). See the [MPData privacy policy](https://mpdata.dev/privacy/) (in Russian).
Dify may keep inputs and results in its own logs, see the [Dify privacy policy](https://dify.ai/privacy).

Questions: [support@mpdata.dev](mailto:support@mpdata.dev)
