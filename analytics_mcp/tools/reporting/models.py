from __future__ import annotations
from typing import List, Optional, Literal, Union, Protocol, Any
from pydantic import BaseModel, Field, field_validator


def coerce_bool(v: Any) -> bool:
    """Coerce various representations to bool, handling agent serialization quirks."""
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        if v.lower() in ("true", "1", "yes"):
            return True
        if v.lower() in ("false", "0", "no"):
            return False
    raise ValueError(f"Cannot coerce {v!r} to bool")

# --- Date Ranges ---

class DateRange(BaseModel):
    """A contiguous set of days: start_date, start_date + 1, ..., end_date."""
    start_date: str = Field(
        ..., 
        description="The inclusive start date for the query in the format 'YYYY-MM-DD'. Cannot be after 'end_date'. The format 'NdaysAgo', 'yesterday', or 'today' is also accepted."
    )
    end_date: str = Field(
        ..., 
        description="The inclusive end date for the query in the format 'YYYY-MM-DD'. Cannot be before 'start_date'. The format 'NdaysAgo', 'yesterday', or 'today' is also accepted."
    )
    name: Optional[str] = Field(None, description="Assigns a name to this date range.")

# --- Filters ---

class StringFilter(BaseModel):
    """The filter for string content."""
    match_type: Literal["EXACT", "BEGINS_WITH", "ENDS_WITH", "CONTAINS", "FULL_REGEXP", "PARTIAL_REGEXP"] = Field(
        "EXACT", description="The match type for this filter."
    )
    value: str = Field(..., description="The string value used for the matching.")
    case_sensitive: bool = Field(False, description="If true, the string value is case sensitive.")

class InListFilter(BaseModel):
    """The result needs to be in a list of string values."""
    values: List[str] = Field(..., description="The list of string values. Must be non-empty.")
    case_sensitive: bool = Field(False, description="If true, the string value is case sensitive.")

class NumericValue(BaseModel):
    """To represent a number."""
    int64_value: Optional[int] = None
    double_value: Optional[float] = None

class NumericFilter(BaseModel):
    """Filters for numeric or date values."""
    operation: Literal["EQUAL", "LESS_THAN", "GREATER_THAN", "LESS_THAN_OR_EQUAL", "GREATER_THAN_OR_EQUAL"] = Field(
        ..., description="The operation type for this filter."
    )
    value: NumericValue = Field(..., description="A numeric value or a date value.")

class BetweenFilter(BaseModel):
    """To express that the result needs to be between two numbers (inclusive)."""
    from_value: NumericValue = Field(..., description="Begins with this number.")
    to_value: NumericValue = Field(..., description="Ends with this number.")

class EmptyFilter(BaseModel):
    """Filter for empty values."""
    pass

# --- Dimension Filters ---

class DimensionFilter(BaseModel):
    """Expresses dimension or metric filters. The fields in the same FilterExpression need to be either all dimensions or all metrics."""
    field_name: Optional[str] = Field(None, description="The dimension name or metric name. Must be a dimension name for DimensionFilter.")
    
    # One of the following
    string_filter: Optional[StringFilter] = None
    in_list_filter: Optional[InListFilter] = None
    numeric_filter: Optional[NumericFilter] = None
    between_filter: Optional[BetweenFilter] = None
    empty_filter: Optional[EmptyFilter] = None

    # Logic composition
    and_group: Optional['DimensionFilterExpressionList'] = None
    or_group: Optional['DimensionFilterExpressionList'] = None
    not_expression: Optional['DimensionFilter'] = None

class DimensionFilterExpressionList(BaseModel):
    """A list of filter expressions."""
    expressions: List['DimensionFilter']

# --- Metric Filters ---

class MetricFilter(BaseModel):
    """Expresses metric filters."""
    field_name: Optional[str] = Field(None, description="The metric name.")
    
    # One of the following (Metric filters usually use numeric/between)
    numeric_filter: Optional[NumericFilter] = None
    between_filter: Optional[BetweenFilter] = None
    
    # Logic composition
    and_group: Optional['MetricFilterExpressionList'] = None
    or_group: Optional['MetricFilterExpressionList'] = None
    not_expression: Optional['MetricFilter'] = None

class MetricFilterExpressionList(BaseModel):
    """A list of metric filter expressions."""
    expressions: List['MetricFilter']


# --- Order Bys ---

class DimensionOrderBy(BaseModel):
    """Sorts by dimension."""
    dimension_name: str = Field(..., description="A dimension name in the request to order by.")
    order_type: Literal["ALPHANUMERIC", "CASE_INSENSITIVE_ALPHANUMERIC", "NUMERIC"] = "ALPHANUMERIC"

class MetricOrderBy(BaseModel):
    """Sorts by metric."""
    metric_name: str = Field(..., description="A metric name in the request to order by.")

class OrderBy(BaseModel):
    """The sort options."""
    desc: bool = Field(False, description="If true, sorts by descending order.")
    
    # One of
    dimension: Optional[DimensionOrderBy] = None
    metric: Optional[MetricOrderBy] = None

    @field_validator("desc", mode="before")
    @classmethod
    def coerce_desc(cls, v):
        return coerce_bool(v)

# --- Pivot Definitions ---

class PivotSelection(BaseModel):
    """Selects the dimension values to pivot."""
    dimension_name: str = Field(..., description="Must be a dimension name from 'dimensions' parameter.")
    dimension_value: str = Field(..., description="Order by only when the named dimension is this value.")

class PivotOrderBy(BaseModel):
    """Sorts by a pivot column group."""
    metric_name: Optional[str] = Field(None, description="In the pivot column group, sorts by this metric.")
    pivot_selections: List[PivotSelection] = Field(..., description="Used to select a dimension name and value in the pivot.")
    desc: bool = Field(False, description="If true, sorts by descending order.")

class Pivot(BaseModel):
    """Describes the pivot structure of the report."""
    field_names: List[str] = Field(..., description="Dimension names for visible columns in the report response. Including 'pivot' is unsupported.")
    order_bys: Optional[List[PivotOrderBy]] = Field(None, description="Specifies how dimensions are ordered in the pivot. In the first Pivot, the OrderBys determine Row and PivotDimensionHeader ordering; in subsequent Pivots, the OrderBys determine only PivotDimensionHeader ordering.")
    offset: Optional[int] = Field(None, description="The row count of the start row. The first row is 0.")
    limit: Optional[int] = Field(None, description="The number of unique combinations of dimension values to return in this pivot.")
    metric_aggregations: Optional[List[Literal["TOTAL", "MINIMUM", "MAXIMUM", "COUNT"]]] = Field(None, description="Aggregate the metrics by dimensions in this pivot using the specified metric_aggregations.")

# Rebuild models for recursive references
DimensionFilter.model_rebuild()
DimensionFilterExpressionList.model_rebuild()
MetricFilter.model_rebuild()
MetricFilterExpressionList.model_rebuild()
