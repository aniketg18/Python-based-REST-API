
from movie_crud_api_client import Client
from movie_crud_api_client.api.default import get_movies_v1_movies_get


def main() -> None:
    with Client(base_url="http://127.0.0.1:8000") as client:
        response = get_movies_v1_movies_get.sync_detailed(
            client=client,
            limit=5,
            skip=0,
            sort_by="title",
            order="asc",
        )

        print("HTTP Status:", response.status_code)

        if response.status_code == 200:
            print("Request successful!")
            print("Response data:")

            data = response.parsed
            print(data)

            if isinstance(data, list):
                print("\nNumber of movies returned:", len(data))
        else:
            print("Request failed.")
            print("Response body:", response.content.decode("utf-8"))


if __name__ == "__main__":
    main()
