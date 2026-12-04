local function latex_command(content, command)
  content:insert(1, pandoc.RawInline('latex', '\\' .. command .. '{'))
  content:insert(pandoc.RawInline('latex', '}'))
  return content
end

function Span(span)
  if span.classes:includes('atomic') then
    return latex_command(span.content, 'dictionaryatomic')
  end
  if span.classes:includes('atomic-reference') then
    return latex_command(span.content, 'dictionaryword')
  end
end

function Link(link)
  if link.target:match('^#dict%-%d+$') then
    link.content = latex_command(link.content, 'dictionaryword')
    return link
  end
end
