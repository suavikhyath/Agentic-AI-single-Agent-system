import pandas as pd

# Example dataframe
df = pd.DataFrame({'Name': ['Alice', 'Bob'], 'Age': [25, 30]})

# Save to Excel
df.to_excel('output.xlsx', index=False)