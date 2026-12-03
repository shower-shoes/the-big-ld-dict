function Span(span)
  if span.classes:includes('atomic') then
    span.content:insert(1, pandoc.RawInline('latex', '\\dictionaryatomic{'))
    span.content:insert(pandoc.RawInline('latex', '}'))
    return span.content
  end
end
