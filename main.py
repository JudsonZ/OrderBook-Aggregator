import requests
from abc import ABC, abstractmethod
import argparse

def main():

    print("Script started!")
    #get command line arguments
    args = get_command_line_args()
    
    quantity = args.quantity

    print(f"Analyzing {quantity} BTC:")

    #init order sources 
    coinbase = CoinbaseOrderBook()
    gemini = GeminiOrderBook()


    #fetch order books
    coinbase_data = coinbase.fetch("https://api.exchange.coinbase.com/products/BTC-USD/book?level=2")
    gemini_data = gemini.fetch("https://api.gemini.com/v1/book/BTCUSD")

    #parse order books 
    coinbase.parse(coinbase_data)
    gemini.parse(gemini_data)


    #merge order books
    general_order_book = GeneralOrderBook()
    general_order_book.add_order_book_source(coinbase)
    general_order_book.add_order_book_source(gemini)
    general_order_book.merge_order_books()

    #calculate cost to buy all desired quantity of BTC
    cost_to_buy = general_order_book.calculate_cost_to_buy(quantity)
    print(f"Cost to buy {quantity} BTC: ${cost_to_buy}")

    #calculate cost to sell all desired quantity of BTC
    sale_revenue = general_order_book.calculate_sell_revenue(quantity)
    print(f"Sale price for {quantity} BTC: ${sale_revenue}")

    #calculate spread
    spread = cost_to_buy - sale_revenue
    print(f"Spread for {quantity} BTC: ${spread}")
    
def get_command_line_args():
    parser = argparse.ArgumentParser(description="XBTC Order Book Aggregator CLI")
    parser.add_argument("--quantity", type=float, default=10.0, help="The quantity of BTC to buy or sell")
    return parser.parse_args()


class GeneralOrderBook:
    def __init__(self):
        self.order_book_sources = []  
        self.bids = []
        self.asks = []

    def add_order_book_source(self, order_book_source):
        self.order_book_sources.append(order_book_source)

    def get_order_book_sources(self):
        return self.order_book_sources

    def merge_order_books(self):
        if len(self.order_book_sources) == 0:
            return print("No order book sources to merge")

        for source in self.order_book_sources:
            self.bids.extend(source.bids)
            self.asks.extend(source.asks)

        self.bids.sort(key=lambda x: x[0], reverse=True)
        self.asks.sort(key=lambda x: x[0])

    #calculate cost to buy all desired quantity of BTC 
    def calculate_cost_to_buy(self, quantity):
        total_cost = 0
        remaining_quantity = quantity
        
        for ask in self.asks:  
            if remaining_quantity <= 0:
                break
            
            available_quantity = ask[1]  
            price = ask[0]               
            
            if available_quantity >= remaining_quantity:
                
                total_cost += price * remaining_quantity
                remaining_quantity = 0
            else:
                
                total_cost += price * available_quantity
                remaining_quantity -= available_quantity
        
        return total_cost

    def calculate_sell_revenue(self, quantity):
        total_revenue = 0
        remaining_quantity = quantity

        for bid in self.bids:
            if remaining_quantity <= 0:
                break
                
            available_quantity = bid[1]
            price = bid[0]

            if available_quantity >= remaining_quantity:
                total_revenue += price * remaining_quantity
                remaining_quantity = 0
            else:
                total_revenue += price * available_quantity
                remaining_quantity -= available_quantity
                
        return total_revenue

                

    

""" 
Order book source: 
    - base_url: 
    - api_key: 
    - parser
"""
class OrderBookSource(ABC):
    def __init__(self):
        self.base_url = "" 
        self.api_key = ""
        self.bids = []
        self.asks = []
        self.exchange = None
        self.last_updated = None

    def fetch(self, url: str):
        headers = {}
        response = requests.get(url, headers=headers)
        response.raise_for_status()  
        return response.json()


    @abstractmethod
    def parse(self, raw_data):
        pass



class CoinbaseOrderBook(OrderBookSource):
    def parse(self, raw_data):

        bids_list = []
        for bid in raw_data['bids']:
            price_string = bid[0]
            size_string = bid[1]
            
            price_float = float(price_string)
            size_float = float(size_string)
            
            processed_bid = [price_float, size_float]
            bids_list.append(processed_bid)
        
        asks_list = []
        for ask in raw_data['asks']:
            price_string = ask[0]
            size_string = ask[1]
            
            price_float = float(price_string)
            size_float = float(size_string)
            
            processed_ask = [price_float, size_float]
            asks_list.append(processed_ask)
        
        self.bids = bids_list
        self.asks = asks_list
        self.timestamp = raw_data.get('time')
        self.exchange = 'coinbase'
        
        print("***coinbase order book parsing successful***")
        return True


class GeminiOrderBook(OrderBookSource):
   def parse(self, raw_data):
       
       bids_list = []
       for bid in raw_data['bids']:
           price_string = bid['price']
           size_string = bid['amount']
           
           price_float = float(price_string)
           size_float = float(size_string)
           
           processed_bid = [price_float, size_float]
           bids_list.append(processed_bid)
       
       asks_list = []
       for ask in raw_data['asks']:
           price_string = ask['price']
           size_string = ask['amount']
           
           price_float = float(price_string)
           size_float = float(size_string)
           
           processed_ask = [price_float, size_float]
           asks_list.append(processed_ask)
       
       self.bids = bids_list
       self.asks = asks_list
       self.timestamp = raw_data.get('time')
       self.exchange = 'gemini'
       
       print("***gemini order book parsing successful***")
       return True




if __name__ == "__main__":
    main()