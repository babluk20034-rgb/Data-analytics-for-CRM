
#%load_ext autoreload
#%autoreload 2

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import pandas as pd # Import pandas
import matplotlib.pyplot as plt
from sklearn.preprocessing import OneHotEncoder
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import sys
sys.path.append('python')  # Ensure the path to your modules is correct

from data_utils.embedding_sql import get_hh_data_for_embeddings
from tqdm import tqdm

# Specify categorical and identifier columns

data = get_hh_data_for_embeddings()
data = data.drop_duplicates()
data.to_pickle('output/household_data_for_embeddings_unsub_10L.pkl')
# data = pd.read_pickle('output/household_data_for_embeddings_8L.pkl')
# assert data.HOUSEHOLD_ID.nunique() == data.HOUSEHOLD_ID.shape[0], "HOUSEHOLD_ID should be unique"
# print(data.type.value_counts())
# num_customers = data.shape[0]

encoding_dim = 16 # This is the dimensionality of our customer embeddings


# Specify identifier, categorical, and excluded columns
id_col = 'HOUSEHOLD_ID'
categorical_features = [
# "DIGITALLY_ENGAGED_12W",
#   "EMAILABLE_12W",
  "FACTS_SEG",
  "MY_NEEDS_SEGMENT",
#  "PRIMARY_DIVISION_ID",
#   "J4U_ENG_IND_12W",
#   "PUSH_ENABLED_12W",
#   "REWARDS_ENG_IND_12W",
#   "TOTAL_FRESHPASS_12W",
  ]
# List of features to exclude from modeling but keep in dataset
exclude_from_modeling = [
    #'FACTS_SEG',
    #'MY_NEEDS_SEGMENT',
    'type',
     'PRIMARY_DIVISION_ID',
    'FISCAL_WEEK_SALES_12W',
 'FISCAL_WEEK_TXNS_12W',
 'FISCAL_WEEK_ITEMS_12W',
 'gross_amount_12W',
    "EMAILABLE_12W",
    # "FACTS_SEG",
    # "MY_NEEDS_SEGMENT",
    "J4U_ENG_IND_12W",
     "PUSH_ENABLED_12W",
    "REWARDS_ENG_IND_12W",
    "TOTAL_FRESHPASS_12W",

    ] # <-- Add your features here


# --- 1. Generate Dummy Customer Data using Pandas ---
# Let's simulate customer data with various attributes:
# - Behavioral: Average transaction value, number of purchases, last purchase recency (days)
# - Demographic: Age, income level (scaled)
# - Engagement: Website visits per month, email open rate (0-1)





# Generate synthetic data
np.random.seed(42) # for reproducibility

# Create a dictionary of data
# data = {
#     'HOUSEHOLD_ID': np.arange(num_customers), # Unique identifier for each customer
#     'avg_transaction_value': np.random.normal(loc=50, scale=20, size=num_customers),
#     'num_purchases': np.random.poisson(lam=10, size=num_customers) + 1, # At least 1 purchase
#     'last_purchase_recency': np.random.exponential(scale=30, size=num_customers), # Days since last purchase
#     'age': np.random.randint(18, 70, size=num_customers),
#     'income_level': np.random.normal(loc=50000, scale=15000, size=num_customers),
#     'website_visits_per_month': np.random.poisson(lam=5, size=num_customers),
#     'email_open_rate': np.random.beta(a=2, b=5, size=num_customers), # Skewed towards lower open rates
#     'customer_segment': np.random.choice(['A', 'B', 'C'], size=num_customers), # Categorical variable
#     'region': np.random.choice(['North', 'South', 'East', 'West'], size=num_customers), # Categorical variable
#     'membership_type': np.random.choice(['Basic', 'Silver', 'Gold', 'Platinum'], size=num_customers) # Categorical variable
# }

# Create a pandas DataFrame

customer_data_df = pd.DataFrame(data)
print(f"Original customer data shape: {customer_data_df.shape}")
print(f"Sample of raw data (first 3 customers):\n{customer_data_df.head(3)}\n")

# --- Categorical Variable Processing: One-hot Encoding with sklearn ---


# One-hot encode categorical columns
ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
cat_ohe = ohe.fit_transform(customer_data_df[categorical_features])
cat_ohe_df = pd.DataFrame(cat_ohe, columns=ohe.get_feature_names_out(categorical_features))

# Identify columns to scale (exclude id and categorical columns)
exclude_from_scaling = [id_col] + categorical_features + exclude_from_modeling
continuous_features = [col for col in customer_data_df.columns if col not in exclude_from_scaling]

# Scale only continuous features
scaler = MinMaxScaler()
scaled_continuous_np = scaler.fit_transform(customer_data_df[continuous_features])
scaled_continuous_df = pd.DataFrame(scaled_continuous_np, columns=continuous_features)

# Combine all for modeling

# Build final dataframe: id, scaled continuous, one-hot categorical, excluded features
model_df = pd.concat([
    customer_data_df[[id_col]].reset_index(drop=True),
    scaled_continuous_df.reset_index(drop=True),
    cat_ohe_df.reset_index(drop=True),
    customer_data_df[exclude_from_modeling].reset_index(drop=True)
], axis=1)

print(f"Shape after scaling and encoding: {model_df.shape}")
print(f"Sample after processing (first 3 customers):\n{model_df.head(3)}\n")

# --- 2. Preprocess Data ---
# Scaling is crucial for neural networks to perform well.
# We'll use MinMaxScaler to scale all features to a range of [0, 1].
scaler = MinMaxScaler()
# Fit and transform the DataFrame. This returns a NumPy array.

# Prepare numpy array for PyTorch (exclude id column)

# Prepare numpy array for PyTorch (exclude id and excluded columns)
model_features = [col for col in model_df.columns if col not in ([id_col] + exclude_from_modeling)]
print(model_features)
model_np = model_df[model_features].values

X = torch.tensor(model_np, dtype=torch.float32)

# Split data into training and validation sets
X_train, X_val = train_test_split(X, test_size=0.2, random_state=42)

# Create DataLoader for batching
batch_size = 5096
train_dataset = TensorDataset(X_train, X_train) # Input and target are the same for autoencoders
train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)

val_dataset = TensorDataset(X_val, X_val)
val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)

# --- 3. Define the Autoencoder Model ---
class Autoencoder(nn.Module):
    def __init__(self, input_dim, encoding_dim):
        super(Autoencoder, self).__init__()
        # Encoder layers
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, encoding_dim), # Bottleneck layer (the embedding)
            nn.ReLU() # Using ReLU for the bottleneck as well
        )
        # Decoder layers
        self.decoder = nn.Sequential(
            nn.Linear(encoding_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Linear(128, input_dim),
            nn.Sigmoid() # Use Sigmoid if input data is scaled to [0, 1]
                         # Use Tanh if input data is scaled to [-1, 1]
                         # Use linear (no activation) if input is not scaled or can be any real number
        )

    def forward(self, x):
        encoded = self.encoder(x)
        decoded = self.decoder(encoded)
        return decoded

# Model parameters
input_dim = model_np.shape[1] # Get input dimension from DataFrame columns

# Instantiate the model
model = Autoencoder(input_dim, encoding_dim).to(device)
print(f"\nAutoencoder Model Architecture:\n{model}\n")

# --- 4. Define Loss Function and Optimizer ---
criterion = nn.MSELoss() # Mean Squared Error for reconstruction loss
# Set learning rate
learning_rate = 0.005  # You can adjust this value
optimizer = optim.Adam(model.parameters(), lr=learning_rate)

# --- 5. Train the Autoencoder ---

num_epochs = 100
history = {'train_loss': [], 'val_loss': []}
best_val_loss = float('inf')
best_model_state = None

print("Starting training...")
for epoch in range(num_epochs):
    model.train() # Set model to training mode
    train_loss = 0
    for data_tensor in train_loader:
        inputs, targets = data_tensor # inputs and targets are the same
        inputs, targets = inputs.to(device), targets.to(device)
        optimizer.zero_grad()
        outputs = model(inputs)
        loss = criterion(outputs, targets)
        loss.backward()
        # Clip gradients to prevent exploding gradients
        #torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        train_loss += loss.item() * inputs.size(0)
        #print(train_loss)
    train_loss /= len(train_loader.dataset)
    history['train_loss'].append(train_loss)

    # Validation phase
    model.eval() # Set model to evaluation mode
    val_loss = 0
    with torch.no_grad(): # Disable gradient calculation for validation
        for data_tensor in val_loader:
            inputs, targets = data_tensor
            inputs, targets = inputs.to(device), targets.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            val_loss += loss.item() * inputs.size(0)
    val_loss /= len(val_loader.dataset)
    history['val_loss'].append(val_loss)

    # Track best model
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        best_model_state = model.state_dict()

    if (epoch + 1) % 1 == 0:
        print(f'Epoch [{epoch+1}/{num_epochs}], Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}')

print("Training complete!")

# Load best model before generating embeddings

# --- Save model to disk ---
import os

model_save_path = 'output/best_autoencoder_model_w_facts_MN_8L.pt'
if best_model_state is not None:
    model.load_state_dict(best_model_state)
    print(f"Loaded best model with validation loss: {best_val_loss:.4f}")
    # Save model state dict
    os.makedirs(os.path.dirname(model_save_path), exist_ok=True)
    torch.save(model.state_dict(), model_save_path)
    print(f"Best model saved to {model_save_path}")

# --- Load model from disk if needed ---
def load_model_from_disk(model, model_path):
    """
    Load model weights from disk into the provided model instance.
    """
    if os.path.exists(model_path):
        model.load_state_dict(torch.load(model_path, map_location=device))
        print(f"Model loaded from {model_path}")
    else:
        print(f"Model file {model_path} not found.")
    return model

# Example usage:
model = load_model_from_disk(model, model_save_path)

# Plotting training and validation loss
plt.figure(figsize=(10, 6))
plt.plot(history['train_loss'], label='Train Loss')
plt.plot(history['val_loss'], label='Validation Loss')
plt.title('Autoencoder Training and Validation Loss')
plt.xlabel('Epoch')
plt.ylabel('Loss (MSE)')
plt.legend()
plt.grid(True)
plt.show()

# --- 6. Generate Customer Embeddings ---
# To get the embeddings, we only need the encoder part of the trained autoencoder.
# We can create a separate model for the encoder or just call the encoder part of the existing model.
model.eval() # Set model to evaluation mode

# Get embeddings for all original scaled customer data

with torch.no_grad():
    # Use the processed numpy array for prediction
    customer_embeddings = model.encoder(torch.tensor(model_np, dtype=torch.float32).to(device)).cpu().numpy()

# Create a DataFrame with HOUSEHOLD_ID and embeddings
embedding_columns = [f"embedding_{i}" for i in range(customer_embeddings.shape[1])]
embeddings_df = pd.DataFrame(customer_embeddings, columns=embedding_columns)
embeddings_df[id_col] = customer_data_df[id_col].values

print(f"\nGenerated Customer Embeddings Shape: {customer_embeddings.shape}")
print(f"Sample of customer embeddings (first 3 customers):\n{embeddings_df.head(3)}\n")

# --- 7. Example: Using Embeddings for Look-Alike Analysis (Conceptual) ---
# In a real scenario, you would now use these embeddings to find similar customers.
# A common way is to calculate cosine similarity between embeddings.

from sklearn.metrics.pairwise import cosine_similarity
import seaborn as sns
from math import ceil

# --- 8. Find unique look-alikes for all 'Target' households and prepare for plotting ---
already_chosen_lookalikes = set()

# --- Vectorized lookalike search with chunking ---
# Set chunk_size parameter (user can change this)

# --- Lookalike assignment: choose method ---
# Set this flag to 'loop' for the current loop, or 'hungarian' for the vectorized assignment
lookalike_assignment_method = 'loop1'  # options: 'loop', 'hungarian'

chunk_size = 3000  # Change this value as needed for your RAM

# Assume 'type' column exists in your original data (if not, adjust as needed)
target_mask = customer_data_df['type'] == 'Target'
target_households = customer_data_df.loc[target_mask, id_col].values

already_chosen_lookalikes = set()
results = []

# Select attributes to include in the output (for plotting)
attributes_to_plot = [id_col, 'type', 'FISCAL_WEEK_SALES_12W_fin', 'FISCAL_WEEK_TXNS_12W_fin',
                      'FISCAL_WEEK_ITEMS_12W_fin', 'FACTS_SEG', 'MY_NEEDS_SEGMENT',
                      'PRIMARY_DIVISION_ID']  # Add or adjust as needed

# Specify variables to restrict lookalike search by (e.g., ['FACTS_SEG'])
restrict_by_vars = ['PRIMARY_DIVISION_ID']  # Set to [] for no restriction, or e.g. ['FACTS_SEG', 'MY_NEEDS_SEGMENT']
customer_data_df['HOUSEHOLD_ID'] = customer_data_df['HOUSEHOLD_ID'].astype('int')  # Ensure HOUSEHOLD_ID is string for consistency
# Create a dictionary to map restrict_by_vars to household IDs
hh_by_restrict_dict = customer_data_df.groupby('PRIMARY_DIVISION_ID')['HOUSEHOLD_ID'].apply(list).to_dict()

num_targets = len(target_households)
num_chunks = ceil(num_targets / chunk_size)

for chunk_idx in tqdm(range(num_chunks), desc='Lookalike Chunks'):
    start = chunk_idx * chunk_size
    end = min((chunk_idx + 1) * chunk_size, num_targets)
    chunk_targets = target_households[start:end]

    # Get seed embeddings for the batch
    seed_embeddings_batch = embeddings_df.loc[embeddings_df[id_col].isin(chunk_targets), embedding_columns].values
    seed_ids_batch = embeddings_df.loc[embeddings_df[id_col].isin(chunk_targets), id_col].values

    # Build candidate mask for all candidates (not already chosen, not any seed in batch, matches restrict_by_vars for at least one seed)
    candidate_mask = pd.Series([True] * len(customer_data_df))
    candidate_mask &= ~customer_data_df[id_col].isin(list(already_chosen_lookalikes) + list(target_households)).values
    candidate_ids = customer_data_df.loc[candidate_mask.values, id_col].values
    candidate_embeddings = embeddings_df.loc[embeddings_df[id_col].isin(candidate_ids), embedding_columns].values
    candidate_ids_set = set(candidate_ids)
    # Compute cosine similarity for all seeds in batch vs all candidates (matrix: chunk_size x candidate_count)
    similarity_matrix = cosine_similarity(seed_embeddings_batch, candidate_embeddings)

    # --- Loop-based assignment ---
    if lookalike_assignment_method == 'loop1':
        batch_chosen_lookalikes = set()
        for i, seed_id in tqdm(enumerate(seed_ids_batch), total=len(seed_ids_batch), desc='Lookalike Assignment'):
            #print(i)
            #remove candidate_ids that are already chosen in batch
            remove_canditate_already_chosen_in_bacth = \
                list(candidate_ids_set.intersection(batch_chosen_lookalikes))
            
            consider_candidate_restrict_by_vars = {}
            for var in restrict_by_vars:
                    seed_val = customer_data_df.loc[customer_data_df[id_col] == seed_id, var].values[0]
                    consider_candidate_restrict_by_vars[var] = hh_by_restrict_dict.get(seed_val, [])
            
            consider_candidates = set.intersection(*(set(lst) for lst in consider_candidate_restrict_by_vars.values()))
            consider_candidates = list(consider_candidates)
            #consider_candidates = consider_candidate_restrict_by_vars[var] #update to use vector
            restrict_mask = np.isin(candidate_ids, consider_candidates) & \
                ~np.isin(candidate_ids, remove_canditate_already_chosen_in_bacth)
            # If no candidates left after restriction, skip this seed
            if not np.any(restrict_mask):
                continue
            similarities = similarity_matrix[i][restrict_mask]
            candidate_ids_restricted = candidate_ids[restrict_mask]
            best_idx = np.argmax(similarities)
            lookalike_id = candidate_ids_restricted[best_idx]
            batch_chosen_lookalikes.add(lookalike_id)
            similarity_score = similarities[best_idx]
            results.append({
                'seed_id': seed_id,
                'lookalike_id': lookalike_id,
                'similarity': similarity_score,
            })
        already_chosen_lookalikes.update(batch_chosen_lookalikes)
    elif lookalike_assignment_method == 'loop':
        # --- Original loop-based assignment ---
        batch_chosen_lookalikes = set()
        for i, seed_id in enumerate(seed_ids_batch):
            restrict_mask = np.ones(len(candidate_ids), dtype=bool)
            combined_exclude = already_chosen_lookalikes | batch_chosen_lookalikes
            restrict_mask &= ~np.isin(candidate_ids, list(combined_exclude))
            # If you want to restrict by vars, add here
            if restrict_by_vars:
                for var in restrict_by_vars:
                    seed_val = customer_data_df.loc[customer_data_df[id_col] == seed_id, var].values[0]
                    restrict_mask &= (customer_data_df.loc[customer_data_df[id_col].isin(candidate_ids), var].values == seed_val)
            if not np.any(restrict_mask):
                continue
            similarities = similarity_matrix[i][restrict_mask]
            candidate_ids_restricted = candidate_ids[restrict_mask]
            best_idx = np.argmax(similarities)
            lookalike_id = candidate_ids_restricted[best_idx]
            batch_chosen_lookalikes.add(lookalike_id)
            similarity_score = similarities[best_idx]
            results.append({
                'seed_id': seed_id,
                'lookalike_id': lookalike_id,
                'similarity': similarity_score,
            })
        already_chosen_lookalikes.update(batch_chosen_lookalikes)


lookalike_df = pd.DataFrame(results)


# --- Merge lookalike_df with customer_data_df to get attributes for seed_id and lookalike_id ---
def merge_lookalike_with_attributes(lookalike_df, customer_data_df, attributes_to_plot):
    # Merge for seed_id
    seed_attrs = customer_data_df[[id_col] + attributes_to_plot].copy()
    seed_attrs = seed_attrs.rename(columns={col: f'seed_{col}' for col in attributes_to_plot})
    seed_attrs = seed_attrs.rename(columns={id_col: 'seed_id'})
    merged = pd.merge(lookalike_df, seed_attrs, on='seed_id', how='left')

    # Merge for lookalike_id
    lookalike_attrs = customer_data_df[[id_col] + attributes_to_plot].copy()
    lookalike_attrs = lookalike_attrs.rename(columns={col: f'lookalike_{col}' for col in attributes_to_plot})
    lookalike_attrs = lookalike_attrs.rename(columns={id_col: 'lookalike_id'})
    merged = pd.merge(merged, lookalike_attrs, on='lookalike_id', how='left')
    return merged

lookalike_df_merged = merge_lookalike_with_attributes(lookalike_df, 
                                                      customer_data_df, 
                                                      [col for col in attributes_to_plot if col != id_col])

lookalike_df_merged['lookalike_type'].value_counts()
lookalike_df_merged.lookalike_id.value_counts()
print(f"\nLook-alike DataFrame with attributes (first 5 rows):\n{lookalike_df_merged.head()}\n")



# Utility function: plot density of two distributions

def plot_density_two_distributions(dist1, dist2, 
                                   label1='Distribution 1', label2='Distribution 2', 
                                   xlabel='Value', title='Density Plot', variable=None):
    """
    Plot the density of two distributions on the same chart, and display p-values for t-test and KS-test.
    Parameters:
        dist1: array-like, first distribution
        dist2: array-like, second distribution
        label1: str, label for first distribution
        label2: str, label for second distribution
        xlabel: str, label for x-axis
        title: str, plot title
        variable: str, variable being analyzed (optional)
    """
    import matplotlib.pyplot as plt
    from scipy import stats
    plt.figure(figsize=(10, 6))
    sns.kdeplot(dist1, label=label1, fill=True, alpha=0.5)
    sns.kdeplot(dist2, label=label2, fill=True, alpha=0.5)
    plt.xlabel(xlabel)
    plt.ylabel('Density')

    # t-test
    t_stat, t_p = stats.ttest_ind(dist1, dist2, equal_var=False)
    # KS-test
    ks_stat, ks_p = stats.ks_2samp(dist1, dist2)

    if variable:
        plot_title = f'{title} ({variable})\nT-test p={t_p:.3g}, KS-test p={ks_p:.3g}'
    else:
        plot_title = f'{title}\nT-test p={t_p:.3g}, KS-test p={ks_p:.3g}'
    plt.title(plot_title)
    plt.legend()
    plt.grid(True)
    # Add p-values as text box
    plt.gcf().text(0.99, 0.01, f'T-test p={t_p:.3g}\nKS-test p={ks_p:.3g}', fontsize=10,
                  ha='right', va='bottom', bbox=dict(facecolor='white', alpha=0.5, edgecolor='gray'))
    plt.tight_layout()
    plt.show()

from scipy import stats
def run_t_test_series(series1, series2):
    series1 = series1.astype('float64')
    series2 = series2.astype('float64')
    
    t_stat, p_value = stats.ttest_ind(series1, series2)
    print(f"T-statistic: {t_stat}, P-value: {p_value}")
    return t_stat, p_value

def kolmogorov_smirnov_test(series1: pd.Series, series2: pd.Series) -> float:
    """
    Performs the Kolmogorov-Smirnov (K-S) test on two pandas Series to determine
    if they are drawn from the same continuous distribution.

    Args:
        series1 (pd.Series): The first series of numerical data.
        series2 (pd.Series): The second series of numerical data.

    Returns:
        float: The p-value from the K-S test. A small p-value (e.g., < 0.05)
               suggests that the two series are drawn from different distributions.
    """
    statistic, p_value = stats.ks_2samp(series1, series2)
    print(f"KS-statistic: {statistic}, P-value: {p_value}")
    return statistic, p_value

#lookalike_df_merged['seed_SALES_PER_TXN'] = lookalike_df_merged['seed_FISCAL_WEEK_SALES_12W'] / lookalike_df_merged['seed_FISCAL_WEEK_TXNS_12W']
#lookalike_df_merged['lookalike_SALES_PER_TXN'] = lookalike_df_merged['lookalike_FISCAL_WEEK_SALES_12W'] / lookalike_df_merged['lookalike_FISCAL_WEEK_TXNS_12W']

analyze_var = 'FISCAL_WEEK_SALES_12W_fin'
transform =  None
upper=500  # Set upper limit for clipping
upper = np.inf

if transform == 'log':
    lookalike_df_merged[f'seed_analyze'] = np.log(lookalike_df_merged[f'seed_{analyze_var}'].astype('float64').clip(upper=upper))
    lookalike_df_merged[f'lookalike_analyze'] = np.log(lookalike_df_merged[f'lookalike_{analyze_var}'].astype('float64').clip(upper=upper))
else:
    lookalike_df_merged[f'seed_analyze'] = lookalike_df_merged[f'seed_{analyze_var}'].astype('float64').clip(upper=upper)
    lookalike_df_merged[f'lookalike_analyze'] = lookalike_df_merged[f'lookalike_{analyze_var}'].astype('float64').clip(upper=upper)

# Run t-test on the transformed data
run_t_test_series(lookalike_df_merged[f'seed_analyze'], 
                  lookalike_df_merged[f'lookalike_analyze']
                  )

plot_density_two_distributions(lookalike_df_merged[f'seed_analyze'],
                               lookalike_df_merged[f'lookalike_analyze'],
                               variable=analyze_var)

kolmogorov_smirnov_test(lookalike_df_merged[f'seed_analyze'], 
                        lookalike_df_merged[f'lookalike_analyze'])

# run_t_test_series(np.log(lookalike_df_merged[f'seed_{analyze_var}'].astype('float64')), 
#                   np.log(lookalike_df_merged[f'lookalike_{analyze_var}'].astype('float64')))

plot_density_two_distributions(
    np.log(lookalike_df_merged[f'seed_{analyze_var}'].astype('float64')), 
    np.log(lookalike_df_merged[f'lookalike_{analyze_var}'].astype('float64'))
    )

# --- Function to plot categorical variable distributions for seed and lookalike populations ---


def plot_categorical_bar(lookalike_df_merged, variable, seed_prefix='seed_', lookalike_prefix='lookalike_'):
    """
    Plots a bar chart comparing the distribution of a categorical variable
    across seed and lookalike populations.
    Args:
        lookalike_df_merged (pd.DataFrame): DataFrame with merged attributes
        variable (str): Name of the categorical variable (without prefix)
        seed_prefix (str): Prefix for seed columns
        lookalike_prefix (str): Prefix for lookalike columns
    """
    import matplotlib.pyplot as plt
    seed_col = f'{seed_prefix}{variable}'
    lookalike_col = f'{lookalike_prefix}{variable}'
    seed_counts = lookalike_df_merged[seed_col].value_counts().sort_index()
    lookalike_counts = lookalike_df_merged[lookalike_col].value_counts().sort_index()
    categories = sorted(set(seed_counts.index).union(set(lookalike_counts.index)))
    seed_vals = [seed_counts.get(cat, 0) for cat in categories]
    lookalike_vals = [lookalike_counts.get(cat, 0) for cat in categories]

    x = np.arange(len(categories))
    width = 0.35
    plt.figure(figsize=(12, 6))
    plt.bar(x - width/2, seed_vals, width, label='Seed Population')
    plt.bar(x + width/2, lookalike_vals, width, label='Lookalike Population')
    plt.xticks(x, categories, rotation=45)
    plt.xlabel(variable)
    plt.ylabel('Count')
    plt.title(f'Distribution of {variable} in Seed vs Lookalike Population ({variable})')
    plt.legend()
    plt.tight_layout()
    plt.show()

# Example usage:
plot_categorical_bar(lookalike_df_merged, 'FACTS_SEG')

# plot_density_two_distributions(
#     lookalike_df['seed_FISCAL_WEEK_SALES_12W'],
#     lookalike_df['lookalike_FISCAL_WEEK_SALES_12W'],
#     label1='Seed Household Sales',
#     label2='Lookalike Household Sales')

# plot_density_two_distributions(
#     lookalike_df['seed_FISCAL_WEEK_TXNS_12W'],
#     lookalike_df['lookalike_FISCAL_WEEK_TXNS_12W'],
#     label1='Seed Household Sales',
#     label2='Lookalike Household Sales')

# --- Visualize model structure as a diagram using torchviz ---
try:
    from torchviz import make_dot
    example_input = torch.randn(1, input_dim).to(device)
    y = model(example_input)
    dot = make_dot(y, params=dict(model.named_parameters()))
    dot.format = 'png'
    dot.render('output/autoencoder_model_diagram', view=True)
    print("Model diagram saved as output/autoencoder_model_diagram.png")
except ImportError:
    print("torchviz is not installed. Install it with 'pip install torchviz' to generate model diagrams.")



# Let's pick a 'seed' customer (e.g., the first customer)
seed_HOUSEHOLD_ID = embeddings_df[id_col].iloc[3]
seed_embedding = embeddings_df.loc[embeddings_df[id_col] == seed_HOUSEHOLD_ID, 
                                   embedding_columns].values.reshape(1, -1)

print(f"Seed customer ID: {seed_HOUSEHOLD_ID}")
print(f"Seed customer embedding:\n{seed_embedding}\n")

# Calculate similarity of the seed customer to all other customers
similarities = cosine_similarity(seed_embedding, embeddings_df[embedding_columns].values)[0]

# Sort customers by similarity in descending order
sorted_indices = np.argsort(similarities)[::-1]
look_alike_customers_ids = [embeddings_df[id_col].iloc[idx] for idx in sorted_indices if embeddings_df[id_col].iloc[idx] != seed_HOUSEHOLD_ID]

print(f"Top 5 look-alike customers for customer {seed_HOUSEHOLD_ID} (excluding self):")
for i in range(5):
    cid = look_alike_customers_ids[i]
    similarity_score = similarities[embeddings_df[embeddings_df[id_col] == cid].index[0]]
    print(f"  Customer ID: {cid}, Similarity Score: {similarity_score:.4f}")



data[data.HOUSEHOLD_ID.isin([seed_HOUSEHOLD_ID]+look_alike_customers_ids[0:5])]

def get_look_alike_customers(customer_data_df, 
                             seed_id, n, already_choosen_ids, restrict_by_vars=[]):
    """
    Get n look-alike customers based on cosine similarity to a seed customer.
    
    Parameters:
    - seed_id: The ID of the seed customer.
    - n: Number of look-alike customers to return.
    - already_choosen_ids: List of IDs already chosen to avoid duplicates.
    
    Returns:
    - List of look-alike customer IDs.
    """
    seed_embedding = embeddings_df.loc[embeddings_df[id_col] == seed_id, embedding_columns].values.reshape(1, -1)

    # --- Enhancement: restrict lookalike pool by matching variables ---
    # Use global variable restrict_by_vars (list of column names) if defined and non-empty
    #restrict_by_vars = globals().get('restrict_by_vars', [])
    candidate_mask = pd.Series([True] * len(customer_data_df))
    if restrict_by_vars:
        for var in restrict_by_vars:
            seed_val = customer_data_df.loc[customer_data_df[id_col] == seed_id, var].values[0]
            candidate_mask &= (customer_data_df[var] == seed_val)
    # Exclude the seed and already chosen
    candidate_mask &= ~customer_data_df[id_col].isin([seed_id] + list(already_choosen_ids)).values
    #print(candidate_mask)
    candidate_ids = customer_data_df.loc[candidate_mask.values, id_col].values
    if len(candidate_ids) == 0:
        return []
    candidate_embeddings = embeddings_df.loc[embeddings_df[id_col].isin(candidate_ids), embedding_columns].values
    similarities = cosine_similarity(seed_embedding, candidate_embeddings)[0]
    # Sort by similarity
    sorted_idx = np.argsort(similarities)[::-1]
    look_alike_customers_ids = [candidate_ids[i] for i in sorted_idx[:n]]
    return look_alike_customers_ids

from data_utils.dbConnector import dbConnector
db_connector = dbConnector(project_id='gcp-abs-udco-mkbz-prod-prj-01')

db_connector.upload_to_bq(
                        dat=lookalike_df_merged, 
                         destination_table='gcp-abs-udco-mkbz-prod-prj-01.udco_ds_dem.sk_insights_reengaged_audience_data_benchmark_audience'
                         )


