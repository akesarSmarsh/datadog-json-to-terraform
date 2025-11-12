#!/usr/bin/env python3
"""
Convert Datadog JSON dashboard format to Terraform HCL configuration
Reverse converter for tf_to_datadog_json.py
"""

import json
import sys


def convert_datadog_json_to_tf(json_file_path, output_file_path, resource_name="dashboard"):
    """Parse Datadog JSON and convert to Terraform HCL"""
    
    print(f"Reading Datadog JSON file: {json_file_path}")
    
    with open(json_file_path, 'r', encoding='utf-8') as f:
        datadog_json = json.load(f)
    
    print(f"Dashboard title: {datadog_json.get('title', 'N/A')}")
    
    # Start building HCL
    hcl_lines = []
    hcl_lines.append(f'resource "datadog_dashboard" "{resource_name}" {{')
    
    # Basic properties
    hcl_lines.append(f'  title       = "{escape_string(datadog_json.get("title", ""))}"')
    
    description = datadog_json.get('description', '')
    if description:
        hcl_lines.append(f'  description = "{escape_string(description)}"')
    
    hcl_lines.append(f'  layout_type = "{datadog_json.get("layout_type", "ordered")}"')
    
    reflow_type = datadog_json.get('reflow_type', 'fixed')
    if reflow_type:
        hcl_lines.append(f'  reflow_type = "{reflow_type}"')
    
    hcl_lines.append('')
    
    # Template variables
    template_vars = datadog_json.get('template_variables', [])
    for tv in template_vars:
        hcl_lines.append('  template_variable {')
        hcl_lines.append(f'    name   = "{tv.get("name", "")}"')
        
        prefix = tv.get('prefix', '')
        if prefix:
            hcl_lines.append(f'    prefix = "{prefix}"')
        
        default = tv.get('default', '*')
        if default and default != '*':
            hcl_lines.append(f'    default = "{default}"')
        
        hcl_lines.append('  }')
        hcl_lines.append('')
    
    print(f"Template variables: {len(template_vars)}")
    
    # Template variable presets
    presets = datadog_json.get('template_variable_presets', [])
    for preset in presets:
        hcl_lines.append('  template_variable_preset {')
        hcl_lines.append(f'    name = "{preset.get("name", "")}"')
        hcl_lines.append('')
        
        preset_tvs = preset.get('template_variables', [])
        for ptv in preset_tvs:
            hcl_lines.append('    template_variable {')
            hcl_lines.append(f'      name  = "{ptv.get("name", "")}"')
            hcl_lines.append(f'      value = "{ptv.get("value", "")}"')
            hcl_lines.append('    }')
        
        hcl_lines.append('  }')
        hcl_lines.append('')
    
    print(f"Template variable presets: {len(presets)}")
    
    # Widgets
    widgets = datadog_json.get('widgets', [])
    for widget in widgets:
        hcl_lines.extend(convert_widget(widget, indent=1))
        hcl_lines.append('')
    
    print(f"Widgets: {len(widgets)}")
    
    hcl_lines.append('}')
    
    # Write output
    with open(output_file_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(hcl_lines))
    
    print(f"\n✓ Successfully generated: {output_file_path}")
    return True


def convert_widget(widget, indent=1):
    """Convert a widget to HCL format"""
    lines = []
    ind = '  ' * indent
    
    lines.append(f'{ind}widget {{')
    
    # Widget layout
    layout = widget.get('layout', {})
    lines.append(f'{ind}  widget_layout {{')
    lines.append(f'{ind}    x      = {layout.get("x", 0)}')
    lines.append(f'{ind}    y      = {layout.get("y", 0)}')
    lines.append(f'{ind}    width  = {layout.get("width", 12)}')
    lines.append(f'{ind}    height = {layout.get("height", 4)}')
    lines.append(f'{ind}  }}')
    lines.append('')
    
    # Widget definition
    definition = widget.get('definition', {})
    widget_type = definition.get('type', '')
    
    if widget_type == 'group':
        lines.extend(convert_group_definition(definition, indent + 1))
    elif widget_type == 'timeseries':
        lines.extend(convert_timeseries_definition(definition, indent + 1))
    elif widget_type == 'query_table':
        lines.extend(convert_query_table_definition(definition, indent + 1))
    elif widget_type == 'query_value':
        lines.extend(convert_query_value_definition(definition, indent + 1))
    
    lines.append(f'{ind}}}')
    
    return lines


def convert_group_definition(definition, indent):
    """Convert group definition to HCL"""
    lines = []
    ind = '  ' * indent
    
    lines.append(f'{ind}group_definition {{')
    lines.append(f'{ind}  title            = "{escape_string(definition.get("title", ""))}"')
    lines.append(f'{ind}  layout_type      = "{definition.get("layout_type", "ordered")}"')
    
    bg_color = definition.get('background_color', 'white')
    if bg_color:
        lines.append(f'{ind}  background_color = "{bg_color}"')
    
    show_title = definition.get('show_title', True)
    lines.append(f'{ind}  show_title       = {str(show_title).lower()}')
    lines.append('')
    
    # Nested widgets
    nested_widgets = definition.get('widgets', [])
    for nested_widget in nested_widgets:
        lines.extend(convert_widget(nested_widget, indent + 1))
        lines.append('')
    
    lines.append(f'{ind}}}')
    
    return lines


def convert_timeseries_definition(definition, indent):
    """Convert timeseries definition to HCL"""
    lines = []
    ind = '  ' * indent
    
    lines.append(f'{ind}timeseries_definition {{')
    lines.append(f'{ind}  title       = "{escape_string(definition.get("title", ""))}"')
    lines.append(f'{ind}  title_size  = "{definition.get("title_size", "16")}"')
    lines.append(f'{ind}  title_align = "{definition.get("title_align", "left")}"')
    
    show_legend = definition.get('show_legend', True)
    lines.append(f'{ind}  show_legend = {str(show_legend).lower()}')
    
    legend_layout = definition.get('legend_layout', 'auto')
    if legend_layout:
        lines.append(f'{ind}  legend_layout = "{legend_layout}"')
    
    legend_columns = definition.get('legend_columns', [])
    if legend_columns:
        cols_str = ', '.join([f'"{col}"' for col in legend_columns])
        lines.append(f'{ind}  legend_columns = [{cols_str}]')
    
    lines.append('')
    
    # Requests
    requests = definition.get('requests', [])
    for request in requests:
        lines.append(f'{ind}  request {{')
        
        # Formulas
        formulas = request.get('formulas', [])
        for formula in formulas:
            lines.append(f'{ind}    formula {{')
            lines.append(f'{ind}      formula_expression = "{escape_string(formula.get("formula", ""))}"')
            lines.append(f'{ind}    }}')
        
        if formulas:
            lines.append('')
        
        # Queries
        queries = request.get('queries', [])
        for query in queries:
            data_source = query.get('data_source', 'metrics')
            if data_source == 'metrics':
                lines.append(f'{ind}    query {{')
                lines.append(f'{ind}      metric_query {{')
                lines.append(f'{ind}        data_source = "{data_source}"')
                lines.append(f'{ind}        name        = "{query.get("name", "query1")}"')
                lines.append(f'{ind}        query       = "{escape_string(query.get("query", ""))}"')
                lines.append(f'{ind}      }}')
                lines.append(f'{ind}    }}')
        
        if queries:
            lines.append('')
        
        # Style
        style = request.get('style', {})
        if style:
            lines.append(f'{ind}    style {{')
            
            palette = style.get('palette', 'dog_classic')
            if palette:
                lines.append(f'{ind}      palette    = "{palette}"')
            
            line_type = style.get('line_type', 'solid')
            if line_type:
                lines.append(f'{ind}      line_type  = "{line_type}"')
            
            line_width = style.get('line_width', 'normal')
            if line_width:
                lines.append(f'{ind}      line_width = "{line_width}"')
            
            lines.append(f'{ind}    }}')
        
        # Display type
        display_type = request.get('display_type', 'line')
        if display_type:
            lines.append(f'{ind}    display_type = "{display_type}"')
        
        lines.append(f'{ind}  }}')
    
    lines.append(f'{ind}}}')
    
    return lines


def convert_query_table_definition(definition, indent):
    """Convert query table definition to HCL"""
    lines = []
    ind = '  ' * indent
    
    lines.append(f'{ind}query_table_definition {{')
    lines.append(f'{ind}  title = "{escape_string(definition.get("title", ""))}"')
    lines.append('')
    
    # Requests
    requests = definition.get('requests', [])
    for request in requests:
        lines.append(f'{ind}  request {{')
        
        # Formulas
        formulas = request.get('formulas', [])
        for formula in formulas:
            lines.append(f'{ind}    formula {{')
            lines.append(f'{ind}      formula_expression = "{escape_string(formula.get("formula", ""))}"')
            
            cell_display_mode = formula.get('cell_display_mode', '')
            if cell_display_mode:
                lines.append(f'{ind}      cell_display_mode = "{cell_display_mode}"')
            
            alias = formula.get('alias', '')
            if alias:
                lines.append(f'{ind}      alias = "{escape_string(alias)}"')
            
            lines.append(f'{ind}    }}')
        
        if formulas:
            lines.append('')
        
        # Queries
        queries = request.get('queries', [])
        for query in queries:
            data_source = query.get('data_source', 'metrics')
            if data_source == 'metrics':
                lines.append(f'{ind}    query {{')
                lines.append(f'{ind}      metric_query {{')
                lines.append(f'{ind}        data_source = "{data_source}"')
                lines.append(f'{ind}        name        = "{query.get("name", "query1")}"')
                lines.append(f'{ind}        query       = "{escape_string(query.get("query", ""))}"')
                
                aggregator = query.get('aggregator', '')
                if aggregator:
                    lines.append(f'{ind}        aggregator  = "{aggregator}"')
                
                lines.append(f'{ind}      }}')
                lines.append(f'{ind}    }}')
        
        if queries:
            lines.append('')
        
        # Sort (if present)
        sort = request.get('sort', {})
        if sort:
            lines.append(f'{ind}    sort {{')
            count = sort.get('count', 500)
            lines.append(f'{ind}      count = {count}')
            
            order_by = sort.get('order_by', [])
            for ob in order_by:
                lines.append(f'{ind}      order_by {{')
                lines.append(f'{ind}        type  = "{ob.get("type", "formula")}"')
                lines.append(f'{ind}        index = {ob.get("index", 0)}')
                lines.append(f'{ind}        order = "{ob.get("order", "desc")}"')
                lines.append(f'{ind}      }}')
            
            lines.append(f'{ind}    }}')
        
        lines.append(f'{ind}  }}')
    
    lines.append(f'{ind}}}')
    
    return lines


def convert_query_value_definition(definition, indent):
    """Convert query value definition to HCL"""
    lines = []
    ind = '  ' * indent
    
    lines.append(f'{ind}query_value_definition {{')
    lines.append(f'{ind}  title       = "{escape_string(definition.get("title", ""))}"')
    lines.append(f'{ind}  title_size  = "{definition.get("title_size", "16")}"')
    lines.append(f'{ind}  title_align = "{definition.get("title_align", "left")}"')
    
    autoscale = definition.get('autoscale', True)
    lines.append(f'{ind}  autoscale   = {str(autoscale).lower()}')
    
    precision = definition.get('precision', 2)
    if precision is not None:
        lines.append(f'{ind}  precision   = {precision}')
    
    lines.append('')
    
    # Requests
    requests = definition.get('requests', [])
    for request in requests:
        lines.append(f'{ind}  request {{')
        
        # Conditional formats
        conditional_formats = request.get('conditional_formats', [])
        for cf in conditional_formats:
            lines.append(f'{ind}    conditional_formats {{')
            lines.append(f'{ind}      comparator  = "{cf.get("comparator", ">")}"')
            lines.append(f'{ind}      value       = {cf.get("value", 0)}')
            lines.append(f'{ind}      palette     = "{cf.get("palette", "white_on_green")}"')
            
            hide_value = cf.get('hide_value', False)
            lines.append(f'{ind}      hide_value  = {str(hide_value).lower()}')
            
            lines.append(f'{ind}    }}')
        
        if conditional_formats:
            lines.append('')
        
        # Formulas
        formulas = request.get('formulas', [])
        for formula in formulas:
            lines.append(f'{ind}    formula {{')
            lines.append(f'{ind}      formula_expression = "{escape_string(formula.get("formula", ""))}"')
            lines.append(f'{ind}    }}')
        
        if formulas:
            lines.append('')
        
        # Queries
        queries = request.get('queries', [])
        for query in queries:
            data_source = query.get('data_source', 'metrics')
            if data_source == 'metrics':
                lines.append(f'{ind}    query {{')
                lines.append(f'{ind}      metric_query {{')
                lines.append(f'{ind}        data_source = "{data_source}"')
                lines.append(f'{ind}        name        = "{query.get("name", "query1")}"')
                lines.append(f'{ind}        query       = "{escape_string(query.get("query", ""))}"')
                
                aggregator = query.get('aggregator', '')
                if aggregator:
                    lines.append(f'{ind}        aggregator  = "{aggregator}"')
                
                lines.append(f'{ind}      }}')
                lines.append(f'{ind}    }}')
        
        # Aggregator
        aggregator = request.get('aggregator', '')
        if aggregator:
            lines.append(f'{ind}    aggregator = "{aggregator}"')
        
        lines.append(f'{ind}  }}')
    
    lines.append(f'{ind}}}')
    
    return lines


def escape_string(s):
    """Escape special characters in strings for HCL"""
    if not isinstance(s, str):
        return str(s)
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


def main():
    if len(sys.argv) < 2:
        print("Usage: python datadog_json_to_tf.py <input_json_file> [output_tf_file] [resource_name]")
        print("\nExample:")
        print("  python datadog_json_to_tf.py dashboard.json dashboard.tf my_dashboard")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else input_file.replace('.json', '.tf')
    resource_name = sys.argv[3] if len(sys.argv) > 3 else "dashboard"
    
    try:
        convert_datadog_json_to_tf(input_file, output_file, resource_name)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
