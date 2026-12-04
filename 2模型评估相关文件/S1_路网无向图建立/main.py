from network_builder import download_network


def main():
    place = input("请输入研究区域：")

    G = download_network(place)

    print("\n数据获取完成，等待后续处理。")


if __name__ == "__main__":
    main()