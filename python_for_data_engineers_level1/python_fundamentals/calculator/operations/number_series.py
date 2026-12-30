from data_models.operation_data_model import NumberSeriesDataModel
class PrimeNumberSeries():
    def __init__(self, last_number):
        self.prime_number_series_data_model = NumberSeriesDataModel(last_number=last_number)

    def execute(self):
        for i in range(0, self.prime_number_series_data_model.last_number):
            #prime number logic 